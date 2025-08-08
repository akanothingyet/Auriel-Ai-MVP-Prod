#!/usr/bin/env python3
"""
Execute Intensive Load Test - 100 Concurrent Users, 25 Video Processing Jobs
===========================================================================

This script executes the comprehensive load test and generates detailed reports.

Created: 2025-01-27
Author: Claude 4 - Testing & Quality Assurance Specialist
"""

import asyncio
import json
import time
import logging
from pathlib import Path
from datetime import datetime
import sys
import os

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from tests.load_testing.ai_systems_100_users_25_jobs_load_test import (
    CustomAISystemsLoadTester,
    CustomLoadTestConfiguration
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/tests/load_testing/intensive_load_test.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

async def execute_intensive_load_test():
    """Execute the intensive load test and generate comprehensive reports."""
    
    logger.info("Starting Intensive AI Systems Load Test Execution")
    logger.info("=" * 80)
    
    # Create test configuration
    config = CustomLoadTestConfiguration(
        concurrent_users=100,
        total_video_jobs=25,
        test_duration_seconds=1800,  # 30 minutes
        ramp_up_time_seconds=180,    # 3 minutes
        base_url="http://localhost:54321",
        database_path="/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/tests/load_testing/intensive_load_test_results.db",
        enable_gpu_monitoring=True,
        enable_detailed_profiling=True
    )
    
    logger.info(f"Test Configuration:")
    logger.info(f"  Concurrent Users: {config.concurrent_users}")
    logger.info(f"  Video Jobs: {config.total_video_jobs}")
    logger.info(f"  Test Duration: {config.test_duration_seconds} seconds")
    logger.info(f"  Ramp-up Time: {config.ramp_up_time_seconds} seconds")
    logger.info(f"  Base URL: {config.base_url}")
    
    # Initialize the load tester
    tester = CustomAISystemsLoadTester(config)
    
    try:
        # Execute the intensive load test
        start_time = time.time()
        logger.info("Executing intensive load test...")
        
        results = await tester.run_intensive_load_test()
        
        end_time = time.time()
        actual_test_duration = end_time - start_time
        
        logger.info(f"Load test completed in {actual_test_duration:.2f} seconds")
        
        # Generate timestamp for file names
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save detailed results
        results_file = f"/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/tests/load_testing/intensive_load_test_results_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        logger.info(f"Detailed results saved to: {results_file}")
        
        # Generate summary report
        summary_report = generate_summary_report(results)
        summary_file = f"/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/tests/load_testing/intensive_load_test_summary_{timestamp}.md"
        
        with open(summary_file, 'w') as f:
            f.write(summary_report)
        
        logger.info(f"Summary report saved to: {summary_file}")
        
        # Print console summary
        print_console_summary(results)
        
        # Return results for further analysis
        return {
            "results": results,
            "results_file": results_file,
            "summary_file": summary_file,
            "database_file": config.database_path,
            "actual_duration": actual_test_duration
        }
        
    except Exception as e:
        logger.error(f"Load test execution failed: {e}")
        raise

def generate_summary_report(results: dict) -> str:
    """Generate a markdown summary report."""
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report = f"""# Intensive AI Systems Load Test Report

**Generated:** {timestamp}
**Test Type:** {results['test_session']['test_type']}
**Session ID:** {results['test_session']['session_id']}

## Test Configuration

- **Concurrent Users:** {results['test_session']['concurrent_users']:,}
- **Video Processing Jobs:** {results['test_session']['total_video_jobs']:,}
- **Test Duration:** {results['test_session']['test_duration_seconds']:,} seconds
- **Users with Jobs:** {results['test_session']['users_with_jobs']:,}
- **Average Jobs per Active User:** {results['test_session']['avg_jobs_per_active_user']:.2f}

## Overall Performance Results

| Metric | Value | Status |
|--------|--------|--------|
| **Overall Result** | {results['overall_result']} | {'✅ PASSED' if results['overall_result'] == 'PASSED' else '❌ FAILED'} |
| **Total Requests** | {results['overall_performance']['total_requests']:,} | - |
| **Successful Requests** | {results['overall_performance']['successful_requests']:,} | - |
| **Failed Requests** | {results['overall_performance']['failed_requests']:,} | - |
| **Success Rate** | {results['overall_performance']['success_rate']:.2%} | {'✅' if results['overall_performance']['success_rate'] >= 0.95 else '⚠️'} |
| **Throughput** | {results['overall_performance']['throughput_rps']:.1f} RPS | {'✅' if results['overall_performance']['throughput_rps'] >= 15 else '⚠️'} |

## Response Time Analysis

| Metric | Value | Threshold | Status |
|--------|--------|-----------|--------|
| **Average Response Time** | {results['response_time_metrics']['average_ms']:.0f}ms | 3000ms | {'✅' if results['response_time_metrics']['average_ms'] <= 3000 else '⚠️'} |
| **Median Response Time** | {results['response_time_metrics']['median_ms']:.0f}ms | - | - |
| **95th Percentile** | {results['response_time_metrics']['p95_ms']:.0f}ms | 8000ms | {'✅' if results['response_time_metrics']['p95_ms'] <= 8000 else '⚠️'} |
| **99th Percentile** | {results['response_time_metrics']['p99_ms']:.0f}ms | - | - |
| **Min Response Time** | {results['response_time_metrics']['min_ms']:.0f}ms | - | - |
| **Max Response Time** | {results['response_time_metrics']['max_ms']:.0f}ms | - | - |

## Resource Utilization

| Resource | Average | Peak | Status |
|----------|---------|------|--------|
| **CPU Usage** | {results['resource_utilization'].get('avg_cpu_percent', 0):.1f}% | {results['resource_utilization'].get('peak_cpu_percent', 0):.1f}% | {'✅' if results['resource_utilization'].get('peak_cpu_percent', 0) <= 80 else '⚠️'} |
| **Memory Usage** | {results['resource_utilization'].get('avg_memory_percent', 0):.1f}% | {results['resource_utilization'].get('peak_memory_percent', 0):.1f}% | {'✅' if results['resource_utilization'].get('peak_memory_percent', 0) <= 85 else '⚠️'} |
| **GPU Usage** | {results['resource_utilization'].get('avg_gpu_percent', 0):.1f}% | {results['resource_utilization'].get('peak_gpu_percent', 0):.1f}% | {'✅' if results['resource_utilization'].get('peak_gpu_percent', 0) <= 90 else '⚠️'} |
| **Concurrent Requests** | {results['resource_utilization'].get('avg_concurrent_requests', 0):.1f} | {results['resource_utilization'].get('peak_concurrent_requests', 0)} | - |
| **Active Connections** | - | {results['resource_utilization'].get('peak_connections', 0)} | - |

## Concurrency Analysis

- **Peak Concurrent Requests:** {results['concurrency_metrics']['peak_concurrent_requests']}
- **Average Concurrent Requests:** {results['concurrency_metrics']['avg_concurrent_requests']:.1f}
- **Concurrent Users:** {results['concurrency_metrics']['concurrent_users']}

## User Distribution Analysis

- **Total Users:** {results['user_distribution']['total_users']:,}
- **Users with Jobs:** {results['user_distribution']['users_with_jobs']:,}
- **Idle Users:** {results['user_distribution']['users_idle']:,}
- **Utilization Rate:** {results['test_efficiency']['utilization_rate']:.2%}
- **Requests per Job:** {results['test_efficiency']['requests_per_job']:.1f}
- **Requests per User:** {results['test_efficiency']['requests_per_user']:.1f}

## AI Systems Performance

| System | Requests | Success Rate | Avg Response Time | P95 Response Time | Throughput | Peak Concurrent | Bottlenecks |
|--------|----------|--------------|-------------------|-------------------|------------|-----------------|-------------|
"""
    
    for system_name, metrics in results['ai_systems_performance'].items():
        bottlenecks_count = len(metrics.get('bottlenecks', []))
        bottleneck_status = '⚠️' if bottlenecks_count > 0 else '✅'
        
        report += f"| **{system_name}** | {metrics['total_requests']:,} | {metrics['success_rate']:.2%} | {metrics['avg_response_time_ms']:.0f}ms | {metrics['p95_response_time_ms']:.0f}ms | {metrics['throughput_rps']:.1f} RPS | {metrics['peak_concurrent_requests']} | {bottleneck_status} {bottlenecks_count} |\n"
    
    # Performance Evaluation
    report += "\n## Performance Evaluation\n\n"
    for criterion, evaluation in results['performance_evaluation'].items():
        status = '✅ PASSED' if evaluation['passed'] else '❌ FAILED'
        report += f"- **{criterion.replace('_', ' ').title()}:** {evaluation['value']:.2f} (Threshold: {evaluation['threshold']}) - {status}\n"
    
    # Bottlenecks
    if results['bottlenecks_detected']:
        report += "\n## Bottlenecks Detected\n\n"
        for i, bottleneck in enumerate(results['bottlenecks_detected'][:10], 1):
            severity_icon = '🔴' if bottleneck['severity'] == 'high' else '🟡'
            report += f"{i}. {severity_icon} **{bottleneck.get('ai_system', 'System')}: {bottleneck['description']}**\n"
            if bottleneck.get('recommendation'):
                report += f"   - *Recommendation:* {bottleneck['recommendation']}\n"
            report += "\n"
    
    # Recommendations
    report += "\n## Optimization Recommendations\n\n"
    for i, recommendation in enumerate(results['optimization_recommendations'][:10], 1):
        report += f"{i}. {recommendation}\n"
    
    # Test Summary
    report += f"\n## Test Execution Summary\n\n"
    report += f"- **Test Duration:** {results['test_session']['test_duration_seconds']} seconds\n"
    report += f"- **Database Location:** `{results['database_path']}`\n"
    report += f"- **Total AI Systems Tested:** {len(results['ai_systems_performance'])}\n"
    report += f"- **Total Bottlenecks Identified:** {len(results['bottlenecks_detected'])}\n"
    
    if results['overall_result'] == 'PASSED':
        report += "\n✅ **All performance criteria met. System ready for production load.**\n"
    else:
        report += "\n⚠️ **Some performance criteria not met. Review bottlenecks and apply recommendations.**\n"
    
    return report

def print_console_summary(results: dict):
    """Print a summary to the console."""
    
    print("\n" + "="*100)
    print("INTENSIVE AI SYSTEMS LOAD TEST RESULTS SUMMARY")
    print("="*100)
    
    # Test Overview
    print(f"\n📊 TEST OVERVIEW")
    print(f"Test Result: {'✅ PASSED' if results['overall_result'] == 'PASSED' else '❌ FAILED'}")
    print(f"Session ID: {results['test_session']['session_id']}")
    print(f"Test Type: {results['test_session']['test_type']}")
    print(f"Duration: {results['test_session']['test_duration_seconds']} seconds")
    
    # Load Configuration
    print(f"\n⚙️ LOAD CONFIGURATION")
    print(f"Concurrent Users: {results['test_session']['concurrent_users']:,}")
    print(f"Video Processing Jobs: {results['test_session']['total_video_jobs']:,}")
    print(f"Users with Jobs: {results['test_session']['users_with_jobs']:,}")
    print(f"User Utilization Rate: {results['test_efficiency']['utilization_rate']:.2%}")
    
    # Performance Metrics
    print(f"\n📈 PERFORMANCE METRICS")
    print(f"Total Requests: {results['overall_performance']['total_requests']:,}")
    print(f"Success Rate: {results['overall_performance']['success_rate']:.2%}")
    print(f"Throughput: {results['overall_performance']['throughput_rps']:.1f} RPS")
    print(f"Average Response Time: {results['response_time_metrics']['average_ms']:.0f}ms")
    print(f"P95 Response Time: {results['response_time_metrics']['p95_ms']:.0f}ms")
    print(f"P99 Response Time: {results['response_time_metrics']['p99_ms']:.0f}ms")
    
    # Resource Utilization
    print(f"\n💻 RESOURCE UTILIZATION")
    print(f"Peak CPU: {results['resource_utilization'].get('peak_cpu_percent', 0):.1f}%")
    print(f"Peak Memory: {results['resource_utilization'].get('peak_memory_percent', 0):.1f}%")
    print(f"Peak GPU: {results['resource_utilization'].get('peak_gpu_percent', 0):.1f}%")
    print(f"Peak Concurrent Requests: {results['resource_utilization'].get('peak_concurrent_requests', 0)}")
    print(f"Peak Connections: {results['resource_utilization'].get('peak_connections', 0)}")
    
    # AI Systems Performance
    print(f"\n🤖 AI SYSTEMS PERFORMANCE")
    print(f"Systems Tested: {len(results['ai_systems_performance'])}")
    
    # Top performing systems
    top_systems = sorted(
        results['ai_systems_performance'].items(),
        key=lambda x: x[1]['total_requests'],
        reverse=True
    )[:5]
    
    print(f"\nTop 5 Most Active Systems:")
    for i, (system_name, metrics) in enumerate(top_systems, 1):
        status = '✅' if metrics['success_rate'] >= 0.95 else '⚠️'
        print(f"  {i}. {status} {system_name}: {metrics['total_requests']} requests, {metrics['success_rate']:.1%} success")
    
    # Bottlenecks
    if results['bottlenecks_detected']:
        print(f"\n⚠️ BOTTLENECKS DETECTED ({len(results['bottlenecks_detected'])})")
        for i, bottleneck in enumerate(results['bottlenecks_detected'][:5], 1):
            severity_icon = '🔴' if bottleneck['severity'] == 'high' else '🟡'
            system = bottleneck.get('ai_system', 'System')
            print(f"  {i}. {severity_icon} {system}: {bottleneck['description']}")
    
    # Performance Criteria
    print(f"\n✅ PERFORMANCE CRITERIA")
    for criterion, evaluation in results['performance_evaluation'].items():
        status = '✅' if evaluation['passed'] else '❌'
        print(f"  {status} {criterion.replace('_', ' ').title()}: {evaluation['value']:.2f} (threshold: {evaluation['threshold']})")
    
    # Key Recommendations
    print(f"\n💡 KEY RECOMMENDATIONS")
    for i, recommendation in enumerate(results['optimization_recommendations'][:5], 1):
        print(f"  {i}. {recommendation}")
    
    # Summary
    print(f"\n" + "="*100)
    if results['overall_result'] == 'PASSED':
        print("✅ CONCLUSION: System performance meets all criteria for 100 concurrent users with 25 video jobs.")
        print("   System is ready for production deployment at this load level.")
    else:
        print("⚠️ CONCLUSION: Some performance criteria not met. Review bottlenecks and apply recommendations.")
        print("   Additional optimization may be required before production deployment.")
    
    print("="*100)

async def main():
    """Main execution function."""
    try:
        # Execute the intensive load test
        test_results = await execute_intensive_load_test()
        
        logger.info("\n" + "="*80)
        logger.info("LOAD TEST EXECUTION COMPLETED SUCCESSFULLY")
        logger.info("="*80)
        logger.info(f"Results file: {test_results['results_file']}")
        logger.info(f"Summary file: {test_results['summary_file']}")
        logger.info(f"Database file: {test_results['database_file']}")
        logger.info(f"Actual test duration: {test_results['actual_duration']:.2f} seconds")
        
        return test_results
        
    except Exception as e:
        logger.error(f"Load test execution failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())