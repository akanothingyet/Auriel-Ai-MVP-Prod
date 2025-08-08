#!/usr/bin/env python3
"""
Concurrent AI Systems Load Test
===============================

Tests the ability of AI systems to handle concurrent requests without crashing.
This validates the stability and scalability of the 52 AI systems under load.
"""

import asyncio
import logging
import json
import time
import concurrent.futures
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import sys

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConcurrentAILoadTester:
    """Load tester for AI systems under concurrent conditions."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ai_engine = None
        self.test_results = {
            'concurrent_requests': {},
            'system_stability': {},
            'performance_under_load': {},
            'error_rates': {},
            'resource_usage': {}
        }
        
        # Test configuration
        self.concurrent_users = [1, 5, 10, 20]  # Gradually increase load
        self.requests_per_user = 3
        self.test_duration = 30  # seconds
        
    async def initialize_ai_engine(self) -> bool:
        """Initialize AI orchestration engine for testing."""
        try:
            self.logger.info("🤖 Initializing AI orchestration engine...")
            
            from backend.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine
            self.ai_engine = AIOrchestrationEngine()
            
            # Wait for initialization
            await asyncio.sleep(2)
            
            # Get initial status
            system_status = self.ai_engine.get_system_status()
            performance_metrics = self.ai_engine.get_performance_metrics()
            
            available_systems = sum(1 for status in system_status.values() if status.get('available', False))
            
            self.logger.info(f"✅ AI engine initialized - {available_systems}/{len(system_status)} systems available")
            return available_systems > 0
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize AI engine: {e}")
            return False
    
    async def simulate_ai_request(self, user_id: int, request_id: int) -> Dict[str, Any]:
        """Simulate a single AI processing request."""
        start_time = time.time()
        request_info = {
            'user_id': user_id,
            'request_id': request_id,
            'start_time': start_time,
            'success': False,
            'response_time': 0,
            'error': None,
            'ai_systems_used': []
        }
        
        try:
            # Simulate different types of AI requests
            request_types = [
                'get_system_status',
                'get_performance_metrics',
                'health_check'
            ]
            
            request_type = request_types[request_id % len(request_types)]
            
            if request_type == 'get_system_status':
                result = self.ai_engine.get_system_status()
                request_info['ai_systems_used'] = list(result.keys())
                
            elif request_type == 'get_performance_metrics':
                result = self.ai_engine.get_performance_metrics()
                request_info['metrics'] = result
                
            elif request_type == 'health_check':
                # Simulate a health check operation
                result = {'status': 'healthy', 'timestamp': time.time()}
                request_info['health_result'] = result
            
            request_info['success'] = True
            
        except Exception as e:
            request_info['error'] = str(e)
            self.logger.warning(f"Request {user_id}-{request_id} failed: {e}")
        
        finally:
            request_info['response_time'] = time.time() - start_time
        
        return request_info
    
    async def run_concurrent_user_simulation(self, num_users: int) -> Dict[str, Any]:
        """Run concurrent user simulation with specified number of users."""
        self.logger.info(f"🚀 Running concurrent test with {num_users} users, {self.requests_per_user} requests each")
        
        start_time = time.time()
        all_requests = []
        
        # Create tasks for all users
        tasks = []
        for user_id in range(num_users):
            for request_id in range(self.requests_per_user):
                task = asyncio.create_task(
                    self.simulate_ai_request(user_id, request_id)
                )
                tasks.append(task)
        
        # Execute all tasks concurrently
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            successful_requests = 0
            failed_requests = 0
            total_response_time = 0
            errors = []
            
            for result in results:
                if isinstance(result, Exception):
                    failed_requests += 1
                    errors.append(str(result))
                else:
                    all_requests.append(result)
                    if result['success']:
                        successful_requests += 1
                        total_response_time += result['response_time']
                    else:
                        failed_requests += 1
                        if result['error']:
                            errors.append(result['error'])
            
            total_time = time.time() - start_time
            success_rate = successful_requests / len(tasks) if tasks else 0
            avg_response_time = total_response_time / successful_requests if successful_requests > 0 else 0
            
            test_result = {
                'num_users': num_users,
                'total_requests': len(tasks),
                'successful_requests': successful_requests,
                'failed_requests': failed_requests,
                'success_rate': success_rate,
                'total_execution_time': total_time,
                'average_response_time': avg_response_time,
                'requests_per_second': len(tasks) / total_time if total_time > 0 else 0,
                'errors': errors[:10],  # First 10 errors
                'request_details': all_requests
            }
            
            self.logger.info(f"✅ {num_users} users: {success_rate:.1%} success rate, {avg_response_time:.3f}s avg response")
            return test_result
            
        except Exception as e:
            self.logger.error(f"❌ Concurrent test with {num_users} users failed: {e}")
            return {
                'num_users': num_users,
                'error': str(e),
                'success_rate': 0
            }
    
    async def monitor_system_stability(self) -> Dict[str, Any]:
        """Monitor system stability during load testing."""
        stability_data = {
            'system_status_changes': [],
            'performance_degradation': [],
            'memory_usage': [],
            'available_systems_over_time': []
        }
        
        try:
            # Monitor for duration of test
            monitor_start = time.time()
            last_status = None
            
            while time.time() - monitor_start < self.test_duration:
                current_time = time.time()
                
                # Get current system status
                try:
                    system_status = self.ai_engine.get_system_status()
                    performance_metrics = self.ai_engine.get_performance_metrics()
                    
                    available_count = sum(1 for status in system_status.values() if status.get('available', False))
                    
                    stability_data['available_systems_over_time'].append({
                        'timestamp': current_time,
                        'available_systems': available_count,
                        'total_systems': len(system_status)
                    })
                    
                    # Check for status changes
                    if last_status is not None:
                        for system_name, status in system_status.items():
                            last_system_status = last_status.get(system_name, {})
                            if status.get('available') != last_system_status.get('available'):
                                stability_data['system_status_changes'].append({
                                    'timestamp': current_time,
                                    'system': system_name,
                                    'from_available': last_system_status.get('available', False),
                                    'to_available': status.get('available', False)
                                })
                    
                    last_status = system_status
                    
                    # Check performance metrics
                    avg_performance = performance_metrics.get('average_performance_score', 0)
                    if avg_performance < 0.7:  # Performance degradation threshold
                        stability_data['performance_degradation'].append({
                            'timestamp': current_time,
                            'performance_score': avg_performance,
                            'availability_percentage': performance_metrics.get('availability_percentage', 0)
                        })
                
                except Exception as e:
                    self.logger.warning(f"Monitoring error: {e}")
                
                await asyncio.sleep(1)  # Monitor every second
            
        except Exception as e:
            self.logger.error(f"System stability monitoring failed: {e}")
            stability_data['monitoring_error'] = str(e)
        
        return stability_data
    
    async def run_comprehensive_load_test(self) -> Dict[str, Any]:
        """Run comprehensive load test with multiple concurrent user levels."""
        self.logger.info("🔥 Starting Comprehensive AI Systems Load Test")
        self.logger.info("=" * 80)
        
        if not await self.initialize_ai_engine():
            return {
                'error': 'Failed to initialize AI engine',
                'timestamp': datetime.now().isoformat()
            }
        
        try:
            # Start system stability monitoring
            monitor_task = asyncio.create_task(self.monitor_system_stability())
            
            # Run concurrent tests with increasing load
            concurrent_results = {}
            
            for num_users in self.concurrent_users:
                self.logger.info(f"📈 Testing with {num_users} concurrent users...")
                
                result = await self.run_concurrent_user_simulation(num_users)
                concurrent_results[num_users] = result
                
                # Brief pause between tests
                await asyncio.sleep(2)
            
            # Wait for monitoring to complete
            await asyncio.sleep(1)  # Give monitoring a bit more time
            monitor_task.cancel()
            
            try:
                stability_data = await monitor_task
            except asyncio.CancelledError:
                stability_data = {'status': 'monitoring_cancelled'}
            
            # Compile final results
            final_results = {
                'test_metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'test_duration': self.test_duration,
                    'concurrent_users_tested': self.concurrent_users,
                    'requests_per_user': self.requests_per_user
                },
                'concurrent_load_results': concurrent_results,
                'system_stability': stability_data,
                'performance_summary': self._analyze_performance(concurrent_results),
                'recommendations': self._generate_load_test_recommendations(concurrent_results, stability_data)
            }
            
            return final_results
            
        except Exception as e:
            self.logger.error(f"❌ Comprehensive load test failed: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
        
        finally:
            # Cleanup
            if self.ai_engine:
                try:
                    self.ai_engine.cleanup()
                    self.logger.info("🧹 AI engine cleanup completed")
                except Exception as cleanup_error:
                    self.logger.warning(f"Cleanup warning: {cleanup_error}")
    
    def _analyze_performance(self, concurrent_results: Dict[int, Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze performance across different load levels."""
        analysis = {
            'scalability_trend': [],
            'performance_degradation': False,
            'optimal_concurrent_users': 1,
            'maximum_throughput': 0,
            'stability_score': 0
        }
        
        try:
            success_rates = []
            response_times = []
            throughputs = []
            
            for num_users, result in concurrent_results.items():
                if 'success_rate' in result and 'average_response_time' in result:
                    success_rate = result['success_rate']
                    response_time = result['average_response_time']
                    throughput = result.get('requests_per_second', 0)
                    
                    success_rates.append(success_rate)
                    response_times.append(response_time)
                    throughputs.append(throughput)
                    
                    analysis['scalability_trend'].append({
                        'concurrent_users': num_users,
                        'success_rate': success_rate,
                        'average_response_time': response_time,
                        'throughput': throughput
                    })
                    
                    # Track optimal performance point
                    if success_rate >= 0.95 and throughput > analysis['maximum_throughput']:
                        analysis['optimal_concurrent_users'] = num_users
                        analysis['maximum_throughput'] = throughput
            
            # Detect performance degradation
            if len(success_rates) >= 2:
                # Check if success rate drops significantly as load increases
                first_success_rate = success_rates[0]
                last_success_rate = success_rates[-1]
                
                if last_success_rate < first_success_rate * 0.8:  # 20% degradation
                    analysis['performance_degradation'] = True
            
            # Calculate stability score (0-100)
            if success_rates:
                avg_success_rate = sum(success_rates) / len(success_rates)
                success_rate_consistency = 1 - (max(success_rates) - min(success_rates))
                analysis['stability_score'] = int((avg_success_rate + success_rate_consistency) / 2 * 100)
        
        except Exception as e:
            analysis['analysis_error'] = str(e)
        
        return analysis
    
    def _generate_load_test_recommendations(self, concurrent_results: Dict[int, Dict[str, Any]], stability_data: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on load test results."""
        recommendations = []
        
        try:
            # Analyze success rates
            success_rates = [result.get('success_rate', 0) for result in concurrent_results.values()]
            avg_success_rate = sum(success_rates) / len(success_rates) if success_rates else 0
            
            if avg_success_rate < 0.9:
                recommendations.append("System reliability needs improvement - success rate below 90%")
            
            # Analyze response times
            response_times = [result.get('average_response_time', 0) for result in concurrent_results.values()]
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            
            if avg_response_time > 1.0:
                recommendations.append("Response times are high - consider performance optimization")
            
            # Analyze stability
            system_changes = len(stability_data.get('system_status_changes', []))
            if system_changes > 5:
                recommendations.append(f"System instability detected - {system_changes} status changes during test")
            
            performance_degradations = len(stability_data.get('performance_degradation', []))
            if performance_degradations > 0:
                recommendations.append("Performance degradation observed under load")
            
            # Scalability recommendations
            max_users_tested = max(concurrent_results.keys()) if concurrent_results else 0
            last_result = concurrent_results.get(max_users_tested, {})
            
            if last_result.get('success_rate', 0) > 0.95:
                recommendations.append(f"System handled {max_users_tested} concurrent users well - consider testing higher loads")
            elif last_result.get('success_rate', 0) < 0.8:
                recommendations.append(f"System struggles with {max_users_tested} concurrent users - optimize before scaling")
            
            # Resource recommendations
            if not recommendations:
                recommendations.append("System performed well under tested load conditions")
                recommendations.append("Continue monitoring performance in production")
        
        except Exception as e:
            recommendations.append(f"Error generating recommendations: {e}")
        
        return recommendations


async def main():
    """Main load test execution."""
    tester = ConcurrentAILoadTester()
    
    print("🔥 Auriel AI Systems - Concurrent Load Test")
    print("=" * 80)
    
    results = await tester.run_comprehensive_load_test()
    
    # Display results summary
    print("\n📊 LOAD TEST RESULTS SUMMARY")
    print("=" * 80)
    
    if 'error' in results:
        print(f"❌ Test failed: {results['error']}")
        return 1
    
    # Display concurrent load results
    concurrent_results = results.get('concurrent_load_results', {})
    for num_users, result in concurrent_results.items():
        success_rate = result.get('success_rate', 0)
        avg_response_time = result.get('average_response_time', 0)
        throughput = result.get('requests_per_second', 0)
        
        status = "✅" if success_rate >= 0.9 else "⚠️" if success_rate >= 0.7 else "❌"
        print(f"{status} {num_users:2d} users: {success_rate:5.1%} success, {avg_response_time:6.3f}s avg, {throughput:5.1f} req/s")
    
    # Display performance summary
    performance_summary = results.get('performance_summary', {})
    print(f"\n📈 Performance Analysis:")
    print(f"   Optimal concurrent users: {performance_summary.get('optimal_concurrent_users', 'unknown')}")
    print(f"   Maximum throughput: {performance_summary.get('maximum_throughput', 0):.1f} req/s")
    print(f"   Stability score: {performance_summary.get('stability_score', 0)}/100")
    print(f"   Performance degradation: {'Yes' if performance_summary.get('performance_degradation', False) else 'No'}")
    
    # Display system stability
    stability = results.get('system_stability', {})
    status_changes = len(stability.get('system_status_changes', []))
    performance_issues = len(stability.get('performance_degradation', []))
    print(f"\n🔧 System Stability:")
    print(f"   System status changes: {status_changes}")
    print(f"   Performance degradation events: {performance_issues}")
    
    # Display recommendations
    recommendations = results.get('recommendations', [])
    if recommendations:
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
    
    # Save detailed results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"concurrent_ai_load_test_results_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📁 Detailed results saved to: {results_file}")
    
    # Determine exit code
    overall_success_rate = sum(
        result.get('success_rate', 0) 
        for result in concurrent_results.values()
    ) / len(concurrent_results) if concurrent_results else 0
    
    stability_score = performance_summary.get('stability_score', 0)
    
    if overall_success_rate >= 0.9 and stability_score >= 80:
        print("\n🎉 EXCELLENT - AI systems handle concurrent load very well!")
        return 0
    elif overall_success_rate >= 0.8 and stability_score >= 60:
        print("\n✅ GOOD - AI systems handle concurrent load adequately")
        return 0
    elif overall_success_rate >= 0.6:
        print("\n⚠️ FAIR - AI systems show some issues under concurrent load")
        return 0
    else:
        print("\n❌ POOR - AI systems struggle significantly under concurrent load")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)