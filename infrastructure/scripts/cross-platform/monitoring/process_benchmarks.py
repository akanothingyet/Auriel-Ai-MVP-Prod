#!/usr/bin/env python3
"""
Process Benchmark Results
=========================

Script to process benchmark results and generate reports.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List


def load_benchmark_results(filepath: str) -> Dict[str, Any]:
    """Load benchmark results from JSON file."""
    with open(filepath, 'r') as f:
        return json.load(f)


def load_previous_results() -> Dict[str, Any]:
    """Load previous benchmark results for comparison."""
    previous_file = Path('benchmark_results_previous.json')
    if previous_file.exists():
        with open(previous_file, 'r') as f:
            return json.load(f)
    return {}


def calculate_change(current: float, previous: float) -> float:
    """Calculate percentage change between values."""
    if previous == 0:
        return 0
    return ((current - previous) / previous) * 100


def process_results(current_results: Dict[str, Any], 
                   previous_results: Dict[str, Any]) -> Dict[str, Any]:
    """Process and compare benchmark results."""
    summary = {
        'timestamp': datetime.now().isoformat(),
        'visual_extraction': {
            'avg_time_ms': 0,
            'change': 0,
            'status': 'unknown'
        },
        'pattern_recognition': {
            'throughput': 0,
            'change': 0,
            'status': 'unknown'
        },
        'storage': {
            'throughput': 0,
            'change': 0,
            'status': 'unknown'
        },
        'pipeline': {
            'avg_time_s': 0,
            'change': 0,
            'status': 'unknown'
        }
    }
    
    # Extract metrics from current results
    benchmarks = current_results.get('benchmarks', [])
    
    for benchmark in benchmarks:
        name = benchmark.get('name', '')
        stats = benchmark.get('stats', {})
        
        if 'visual_feature_extraction' in name:
            summary['visual_extraction']['avg_time_ms'] = stats.get('mean', 0) * 1000
            
        elif 'pattern_recognition' in name:
            # Calculate throughput from timing
            if stats.get('mean', 0) > 0:
                summary['pattern_recognition']['throughput'] = 1.0 / stats['mean']
                
        elif 'feature_store' in name:
            if stats.get('mean', 0) > 0:
                summary['storage']['throughput'] = 1.0 / stats['mean']
                
        elif 'end_to_end' in name:
            summary['pipeline']['avg_time_s'] = stats.get('mean', 0)
    
    # Compare with previous results if available
    if previous_results:
        prev_summary = previous_results.get('summary', {})
        
        # Visual extraction comparison
        if prev_summary.get('visual_extraction'):
            prev_val = prev_summary['visual_extraction']['avg_time_ms']
            curr_val = summary['visual_extraction']['avg_time_ms']
            change = calculate_change(curr_val, prev_val)
            summary['visual_extraction']['change'] = round(change, 2)
            summary['visual_extraction']['status'] = '✅' if change <= 5 else '⚠️' if change <= 20 else '❌'
        
        # Pattern recognition comparison
        if prev_summary.get('pattern_recognition'):
            prev_val = prev_summary['pattern_recognition']['throughput']
            curr_val = summary['pattern_recognition']['throughput']
            change = calculate_change(curr_val, prev_val)
            summary['pattern_recognition']['change'] = round(change, 2)
            summary['pattern_recognition']['status'] = '✅' if change >= -5 else '⚠️' if change >= -20 else '❌'
        
        # Storage comparison
        if prev_summary.get('storage'):
            prev_val = prev_summary['storage']['throughput']
            curr_val = summary['storage']['throughput']
            change = calculate_change(curr_val, prev_val)
            summary['storage']['change'] = round(change, 2)
            summary['storage']['status'] = '✅' if change >= -5 else '⚠️' if change >= -20 else '❌'
        
        # Pipeline comparison
        if prev_summary.get('pipeline'):
            prev_val = prev_summary['pipeline']['avg_time_s']
            curr_val = summary['pipeline']['avg_time_s']
            change = calculate_change(curr_val, prev_val)
            summary['pipeline']['change'] = round(change, 2)
            summary['pipeline']['status'] = '✅' if change <= 5 else '⚠️' if change <= 20 else '❌'
    
    return summary


def generate_html_report(summary: Dict[str, Any], detailed_results: Dict[str, Any]) -> str:
    """Generate HTML report from benchmark results."""
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>ML Benchmark Report - {summary['timestamp']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .good {{ color: green; }}
        .warning {{ color: orange; }}
        .bad {{ color: red; }}
        h2 {{ color: #333; }}
    </style>
</head>
<body>
    <h1>ML Performance Benchmark Report</h1>
    <p>Generated: {summary['timestamp']}</p>
    
    <h2>Summary</h2>
    <table>
        <tr>
            <th>Component</th>
            <th>Metric</th>
            <th>Value</th>
            <th>Change</th>
            <th>Status</th>
        </tr>
        <tr>
            <td>Visual Feature Extraction</td>
            <td>Average Time</td>
            <td>{summary['visual_extraction']['avg_time_ms']:.2f} ms</td>
            <td class="{'good' if summary['visual_extraction']['change'] <= 5 else 'warning' if summary['visual_extraction']['change'] <= 20 else 'bad'}">{summary['visual_extraction']['change']:+.1f}%</td>
            <td>{summary['visual_extraction']['status']}</td>
        </tr>
        <tr>
            <td>Pattern Recognition</td>
            <td>Throughput</td>
            <td>{summary['pattern_recognition']['throughput']:.1f}/s</td>
            <td class="{'good' if summary['pattern_recognition']['change'] >= -5 else 'warning' if summary['pattern_recognition']['change'] >= -20 else 'bad'}">{summary['pattern_recognition']['change']:+.1f}%</td>
            <td>{summary['pattern_recognition']['status']}</td>
        </tr>
        <tr>
            <td>Feature Store</td>
            <td>Throughput</td>
            <td>{summary['storage']['throughput']:.1f}/s</td>
            <td class="{'good' if summary['storage']['change'] >= -5 else 'warning' if summary['storage']['change'] >= -20 else 'bad'}">{summary['storage']['change']:+.1f}%</td>
            <td>{summary['storage']['status']}</td>
        </tr>
        <tr>
            <td>End-to-End Pipeline</td>
            <td>Average Time</td>
            <td>{summary['pipeline']['avg_time_s']:.2f}s</td>
            <td class="{'good' if summary['pipeline']['change'] <= 5 else 'warning' if summary['pipeline']['change'] <= 20 else 'bad'}">{summary['pipeline']['change']:+.1f}%</td>
            <td>{summary['pipeline']['status']}</td>
        </tr>
    </table>
    
    <h2>Detailed Results</h2>
    <table>
        <tr>
            <th>Test</th>
            <th>Mean</th>
            <th>Min</th>
            <th>Max</th>
            <th>Std Dev</th>
            <th>Iterations</th>
        </tr>
"""
    
    for benchmark in detailed_results.get('benchmarks', []):
        stats = benchmark.get('stats', {})
        html += f"""
        <tr>
            <td>{benchmark.get('name', 'Unknown')}</td>
            <td>{stats.get('mean', 0)*1000:.2f} ms</td>
            <td>{stats.get('min', 0)*1000:.2f} ms</td>
            <td>{stats.get('max', 0)*1000:.2f} ms</td>
            <td>{stats.get('stddev', 0)*1000:.2f} ms</td>
            <td>{stats.get('iterations', 0)}</td>
        </tr>
"""
    
    html += """
    </table>
</body>
</html>
"""
    
    return html


def main():
    if len(sys.argv) < 2:
        print("Usage: process_benchmarks.py <benchmark_results.json>")
        sys.exit(1)
    
    # Load current results
    current_results = load_benchmark_results(sys.argv[1])
    
    # Load previous results for comparison
    previous_results = load_previous_results()
    
    # Process results
    summary = process_results(current_results, previous_results)
    
    # Save summary
    with open('benchmark_summary.json', 'w') as f:
        json.dump({'summary': summary, 'detailed': current_results}, f, indent=2)
    
    # Generate HTML report
    html_report = generate_html_report(summary, current_results)
    with open('benchmark_report.html', 'w') as f:
        f.write(html_report)
    
    # Save current results as previous for next comparison
    with open('benchmark_results_previous.json', 'w') as f:
        json.dump(current_results, f)
    
    print("Benchmark processing complete!")
    print(f"Summary saved to: benchmark_summary.json")
    print(f"HTML report saved to: benchmark_report.html")


if __name__ == "__main__":
    main()