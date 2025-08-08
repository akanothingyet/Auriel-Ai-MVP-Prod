#!/usr/bin/env python3
"""
Check Resource Limits
=====================

Script to check if resource usage is within acceptable limits.
"""

import json
import sys
from typing import Dict, Any, List, Tuple


# Resource limits configuration
RESOURCE_LIMITS = {
    'memory': {
        'max_delta_mb': 1000,  # Max memory increase per operation
        'max_peak_mb': 4096,   # Max peak memory usage
        'warning_delta_mb': 500,
        'warning_peak_mb': 2048
    },
    'gpu_memory': {
        'max_delta_mb': 2048,
        'max_peak_mb': 8192,
        'warning_delta_mb': 1024,
        'warning_peak_mb': 4096
    },
    'execution_time': {
        'visual_extraction_ms': 500,
        'pattern_recognition_ms': 50,
        'feature_store_ms': 100,
        'warning_factor': 0.8  # Warn at 80% of limit
    }
}


def load_resource_report(filepath: str) -> Dict[str, Any]:
    """Load resource monitoring report."""
    with open(filepath, 'r') as f:
        return json.load(f)


def check_memory_limits(report: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Check memory usage against limits."""
    issues = []
    
    measurements = report.get('measurements', [])
    
    for measurement in measurements:
        operation = measurement.get('operation', 'unknown')
        memory_delta = measurement.get('memory_delta_mb', 0)
        peak_memory = measurement.get('peak_memory_mb', 0)
        
        # Check memory delta
        if memory_delta > RESOURCE_LIMITS['memory']['max_delta_mb']:
            issues.append(('error', f"{operation}: Memory delta {memory_delta:.1f}MB exceeds limit of {RESOURCE_LIMITS['memory']['max_delta_mb']}MB"))
        elif memory_delta > RESOURCE_LIMITS['memory']['warning_delta_mb']:
            issues.append(('warning', f"{operation}: Memory delta {memory_delta:.1f}MB approaching limit"))
        
        # Check peak memory
        if peak_memory > RESOURCE_LIMITS['memory']['max_peak_mb']:
            issues.append(('error', f"{operation}: Peak memory {peak_memory:.1f}MB exceeds limit of {RESOURCE_LIMITS['memory']['max_peak_mb']}MB"))
        elif peak_memory > RESOURCE_LIMITS['memory']['warning_peak_mb']:
            issues.append(('warning', f"{operation}: Peak memory {peak_memory:.1f}MB approaching limit"))
    
    return issues


def check_gpu_memory_limits(report: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Check GPU memory usage against limits."""
    issues = []
    
    measurements = report.get('measurements', [])
    
    for measurement in measurements:
        operation = measurement.get('operation', 'unknown')
        gpu_memory_delta = measurement.get('gpu_memory_delta_mb', 0)
        gpu_peak_memory = measurement.get('gpu_peak_memory_mb', 0)
        
        if gpu_memory_delta == 0 and gpu_peak_memory == 0:
            continue  # Skip if no GPU usage
        
        # Check GPU memory delta
        if gpu_memory_delta > RESOURCE_LIMITS['gpu_memory']['max_delta_mb']:
            issues.append(('error', f"{operation}: GPU memory delta {gpu_memory_delta:.1f}MB exceeds limit of {RESOURCE_LIMITS['gpu_memory']['max_delta_mb']}MB"))
        elif gpu_memory_delta > RESOURCE_LIMITS['gpu_memory']['warning_delta_mb']:
            issues.append(('warning', f"{operation}: GPU memory delta {gpu_memory_delta:.1f}MB approaching limit"))
        
        # Check GPU peak memory
        if gpu_peak_memory > RESOURCE_LIMITS['gpu_memory']['max_peak_mb']:
            issues.append(('error', f"{operation}: GPU peak memory {gpu_peak_memory:.1f}MB exceeds limit of {RESOURCE_LIMITS['gpu_memory']['max_peak_mb']}MB"))
        elif gpu_peak_memory > RESOURCE_LIMITS['gpu_memory']['warning_peak_mb']:
            issues.append(('warning', f"{operation}: GPU peak memory {gpu_peak_memory:.1f}MB approaching limit"))
    
    return issues


def check_execution_time_limits(report: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Check execution times against limits."""
    issues = []
    
    measurements = report.get('measurements', [])
    
    for measurement in measurements:
        operation = measurement.get('operation', 'unknown')
        duration_ms = measurement.get('duration_ms', 0)
        
        # Check specific operation types
        if 'visual_extraction' in operation:
            limit = RESOURCE_LIMITS['execution_time']['visual_extraction_ms']
            if duration_ms > limit:
                issues.append(('error', f"{operation}: Execution time {duration_ms:.1f}ms exceeds limit of {limit}ms"))
            elif duration_ms > limit * RESOURCE_LIMITS['execution_time']['warning_factor']:
                issues.append(('warning', f"{operation}: Execution time {duration_ms:.1f}ms approaching limit"))
        
        elif 'pattern_recognition' in operation:
            limit = RESOURCE_LIMITS['execution_time']['pattern_recognition_ms']
            if duration_ms > limit:
                issues.append(('error', f"{operation}: Execution time {duration_ms:.1f}ms exceeds limit of {limit}ms"))
            elif duration_ms > limit * RESOURCE_LIMITS['execution_time']['warning_factor']:
                issues.append(('warning', f"{operation}: Execution time {duration_ms:.1f}ms approaching limit"))
        
        elif 'feature_store' in operation:
            limit = RESOURCE_LIMITS['execution_time']['feature_store_ms']
            if duration_ms > limit:
                issues.append(('error', f"{operation}: Execution time {duration_ms:.1f}ms exceeds limit of {limit}ms"))
            elif duration_ms > limit * RESOURCE_LIMITS['execution_time']['warning_factor']:
                issues.append(('warning', f"{operation}: Execution time {duration_ms:.1f}ms approaching limit"))
    
    return issues


def generate_summary(report: Dict[str, Any], issues: List[Tuple[str, str]]) -> Dict[str, Any]:
    """Generate summary of resource usage."""
    summary = report.get('summary', {})
    
    return {
        'total_operations': summary.get('total_operations', 0),
        'avg_duration_ms': summary.get('avg_duration_ms', 0),
        'max_memory_delta_mb': summary.get('max_memory_delta_mb', 0),
        'max_gpu_memory_mb': summary.get('max_gpu_memory_mb', 0),
        'errors': len([i for i in issues if i[0] == 'error']),
        'warnings': len([i for i in issues if i[0] == 'warning']),
        'status': 'fail' if any(i[0] == 'error' for i in issues) else 'warning' if any(i[0] == 'warning' for i in issues) else 'pass'
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: check_resource_limits.py <resource_report.json>")
        sys.exit(1)
    
    # Load report
    report = load_resource_report(sys.argv[1])
    
    # Check limits
    issues = []
    issues.extend(check_memory_limits(report))
    issues.extend(check_gpu_memory_limits(report))
    issues.extend(check_execution_time_limits(report))
    
    # Generate summary
    summary = generate_summary(report, issues)
    
    # Print results
    print(f"\nResource Usage Check Summary")
    print("=" * 40)
    print(f"Total Operations: {summary['total_operations']}")
    print(f"Average Duration: {summary['avg_duration_ms']:.1f}ms")
    print(f"Max Memory Delta: {summary['max_memory_delta_mb']:.1f}MB")
    print(f"Max GPU Memory: {summary['max_gpu_memory_mb']:.1f}MB")
    print(f"\nErrors: {summary['errors']}")
    print(f"Warnings: {summary['warnings']}")
    print(f"Status: {summary['status'].upper()}")
    
    if issues:
        print("\nIssues Found:")
        print("-" * 40)
        for level, message in sorted(issues, key=lambda x: x[0]):
            icon = "❌" if level == "error" else "⚠️"
            print(f"{icon} [{level.upper()}] {message}")
    
    # Exit with appropriate code
    if summary['status'] == 'fail':
        sys.exit(1)
    elif summary['status'] == 'warning':
        sys.exit(0)  # Don't fail CI on warnings
    else:
        print("\n✅ All resource usage within limits!")
        sys.exit(0)


if __name__ == "__main__":
    main()