#!/usr/bin/env python3
"""Monitor GPU usage on macOS with Metal Performance Shaders."""
import subprocess
import time
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src" / "python"))

from core.gpu_optimization import metal_optimizer


def monitor_gpu_usage():
    """Monitor GPU usage continuously."""
    print("🔍 GPU Monitoring for Auriel AI")
    print("=" * 50)
    
    # Display GPU info
    if metal_optimizer.is_apple_silicon:
        gpu_info = metal_optimizer.gpu_info
        print(f"Chip: {gpu_info['chip']}")
        print(f"GPU Cores: {gpu_info['gpu_cores']}")
        print(f"Unified Memory: {gpu_info['unified_memory_gb']:.1f} GB")
        print(f"Metal Support: {gpu_info['metal_version']}")
    else:
        print("Not running on Apple Silicon")
        return
    
    print("\nMonitoring GPU activity...")
    print("Press Ctrl+C to stop\n")
    
    try:
        while True:
            # Get current time
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            # Get memory pressure
            mem_result = subprocess.run(
                ["memory_pressure"],
                capture_output=True,
                text=True
            )
            
            # Parse memory pressure output
            lines = mem_result.stdout.split('\n')
            for line in lines:
                if "System-wide memory free percentage" in line:
                    free_pct = line.split(":")[-1].strip().rstrip('%')
                    used_pct = 100 - float(free_pct)
                    
                    # Get process activity
                    proc_result = subprocess.run(
                        ["ps", "-eo", "pid,ppid,%cpu,%mem,comm"],
                        capture_output=True,
                        text=True
                    )
                    
                    # Find GPU-intensive processes
                    gpu_processes = []
                    for proc_line in proc_result.stdout.split('\n')[1:]:
                        parts = proc_line.split()
                        if len(parts) >= 5:
                            cpu = float(parts[2])
                            mem = float(parts[3])
                            name = ' '.join(parts[4:])
                            
                            # Filter for potentially GPU-using processes
                            if cpu > 10 or mem > 5:
                                if any(gpu_keyword in name.lower() for gpu_keyword in 
                                      ['video', 'metal', 'gpu', 'render', 'encode', 'decode', 
                                       'tensorflow', 'pytorch', 'auriel']):
                                    gpu_processes.append({
                                        'name': name,
                                        'cpu': cpu,
                                        'mem': mem
                                    })
                    
                    # Display status
                    print(f"\r[{timestamp}] Memory Used: {used_pct:.1f}% | ", end="")
                    
                    if gpu_processes:
                        top_proc = max(gpu_processes, key=lambda x: x['cpu'])
                        print(f"Active: {top_proc['name']} (CPU: {top_proc['cpu']:.1f}%, MEM: {top_proc['mem']:.1f}%)", end="")
                    else:
                        print("No GPU-intensive processes detected", end="")
                    
                    sys.stdout.flush()
                    break
            
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")


def benchmark_gpu():
    """Run GPU benchmarks."""
    print("\n🚀 Running GPU benchmarks...")
    results = metal_optimizer.benchmark_performance()
    
    if results:
        print("\nBenchmark Results:")
        for test, duration in results.items():
            print(f"  {test}: {duration:.3f}s")
    
    # Display optimization settings
    video_settings = metal_optimizer.optimize_for_video_processing()
    print("\nRecommended Video Processing Settings:")
    for key, value in video_settings.items():
        if isinstance(value, dict):
            print(f"  {key}:")
            for k, v in value.items():
                print(f"    {k}: {v}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="GPU monitoring and benchmarking")
    parser.add_argument("--benchmark", action="store_true", help="Run benchmarks")
    args = parser.parse_args()
    
    if args.benchmark:
        benchmark_gpu()
    else:
        monitor_gpu_usage()