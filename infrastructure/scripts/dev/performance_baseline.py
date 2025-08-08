#!/usr/bin/env python3
"""Performance baseline script for Auriel AI."""
import time
import json
import platform
import subprocess
from pathlib import Path
from datetime import datetime
import sys

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src" / "python"))

from core.gpu_optimization import metal_optimizer
from core.database import get_engine
from core.redis_client import redis_client
import numpy as np


class PerformanceBaseline:
    """Run performance baseline tests."""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "tests": {}
        }
    
    def run_cpu_benchmark(self):
        """Benchmark CPU performance."""
        print("Running CPU benchmark...")
        
        # Matrix multiplication
        size = 2048
        a = np.random.rand(size, size)
        b = np.random.rand(size, size)
        
        start = time.perf_counter()
        _ = np.dot(a, b)
        duration = time.perf_counter() - start
        
        self.results["tests"]["cpu_matrix_multiply"] = {
            "size": size,
            "duration": duration,
            "gflops": (2 * size**3) / (duration * 1e9)
        }
        
        # Prime number calculation
        def count_primes(n):
            count = 0
            for num in range(2, n + 1):
                if all(num % i != 0 for i in range(2, int(num**0.5) + 1)):
                    count += 1
            return count
        
        start = time.perf_counter()
        prime_count = count_primes(10000)
        duration = time.perf_counter() - start
        
        self.results["tests"]["cpu_prime_calculation"] = {
            "n": 10000,
            "count": prime_count,
            "duration": duration
        }
    
    def run_memory_benchmark(self):
        """Benchmark memory performance."""
        print("Running memory benchmark...")
        
        # Memory allocation and access
        size = 100_000_000  # 100M floats (~800MB)
        
        # Sequential write
        start = time.perf_counter()
        data = np.zeros(size, dtype=np.float64)
        for i in range(0, size, 1000):
            data[i] = i
        write_duration = time.perf_counter() - start
        
        # Random access
        indices = np.random.randint(0, size, 100000)
        start = time.perf_counter()
        _ = data[indices].sum()
        read_duration = time.perf_counter() - start
        
        self.results["tests"]["memory_performance"] = {
            "size_mb": size * 8 / 1024 / 1024,
            "sequential_write_duration": write_duration,
            "random_read_duration": read_duration,
            "write_bandwidth_gb_s": (size * 8 / 1e9) / write_duration
        }
    
    def run_disk_benchmark(self):
        """Benchmark disk I/O performance."""
        print("Running disk I/O benchmark...")
        
        test_file = Path("data/processing/temp/benchmark_test.bin")
        test_file.parent.mkdir(exist_ok=True)
        
        # Write test
        size_mb = 100
        data = np.random.bytes(size_mb * 1024 * 1024)
        
        start = time.perf_counter()
        with open(test_file, 'wb') as f:
            f.write(data)
        write_duration = time.perf_counter() - start
        
        # Read test
        start = time.perf_counter()
        with open(test_file, 'rb') as f:
            _ = f.read()
        read_duration = time.perf_counter() - start
        
        # Cleanup
        test_file.unlink()
        
        self.results["tests"]["disk_io"] = {
            "size_mb": size_mb,
            "write_duration": write_duration,
            "read_duration": read_duration,
            "write_speed_mb_s": size_mb / write_duration,
            "read_speed_mb_s": size_mb / read_duration
        }
    
    def run_database_benchmark(self):
        """Benchmark database performance."""
        print("Running database benchmark...")
        
        try:
            engine = get_engine()
            
            # Connection test
            from sqlalchemy import text
            start = time.perf_counter()
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.scalar()
            connection_duration = time.perf_counter() - start
            
            self.results["tests"]["database"] = {
                "connection_time": connection_duration,
                "status": "connected"
            }
        except Exception as e:
            self.results["tests"]["database"] = {
                "status": "error",
                "error": str(e)
            }
    
    def run_redis_benchmark(self):
        """Benchmark Redis performance."""
        print("Running Redis benchmark...")
        
        try:
            # Ping test
            start = time.perf_counter()
            redis_client.ping()
            ping_duration = time.perf_counter() - start
            
            # Set/Get test
            test_data = "x" * 1000  # 1KB string
            iterations = 1000
            
            start = time.perf_counter()
            for i in range(iterations):
                redis_client.set(f"benchmark_key_{i}", test_data)
            set_duration = time.perf_counter() - start
            
            start = time.perf_counter()
            for i in range(iterations):
                redis_client.get(f"benchmark_key_{i}")
            get_duration = time.perf_counter() - start
            
            # Cleanup
            for i in range(iterations):
                redis_client.delete(f"benchmark_key_{i}")
            
            self.results["tests"]["redis"] = {
                "ping_time": ping_duration,
                "set_ops_per_sec": iterations / set_duration,
                "get_ops_per_sec": iterations / get_duration,
                "status": "connected"
            }
        except Exception as e:
            self.results["tests"]["redis"] = {
                "status": "error",
                "error": str(e)
            }
    
    def run_gpu_benchmark(self):
        """Benchmark GPU performance if available."""
        print("Running GPU benchmark...")
        
        if metal_optimizer.is_apple_silicon:
            gpu_info = metal_optimizer.gpu_info
            benchmarks = metal_optimizer.benchmark_performance()
            
            self.results["tests"]["gpu"] = {
                "chip": gpu_info["chip"],
                "gpu_cores": gpu_info["gpu_cores"],
                "unified_memory_gb": gpu_info["unified_memory_gb"],
                "benchmarks": benchmarks
            }
        else:
            self.results["tests"]["gpu"] = {
                "status": "not_available"
            }
    
    def run_all_benchmarks(self):
        """Run all performance benchmarks."""
        print("Starting performance baseline tests...\n")
        
        self.run_cpu_benchmark()
        self.run_memory_benchmark()
        self.run_disk_benchmark()
        self.run_database_benchmark()
        self.run_redis_benchmark()
        self.run_gpu_benchmark()
        
        # Save results
        output_file = Path("data/logs/performance_baseline.json")
        output_file.parent.mkdir(exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\nResults saved to: {output_file}")
        return self.results
    
    def print_summary(self):
        """Print performance summary."""
        print("\n=== Performance Baseline Summary ===\n")
        
        for test_name, test_results in self.results["tests"].items():
            print(f"{test_name.upper()}:")
            
            if isinstance(test_results, dict):
                for key, value in test_results.items():
                    if isinstance(value, float):
                        print(f"  {key}: {value:.4f}")
                    else:
                        print(f"  {key}: {value}")
            print()


def compare_baselines(baseline1_file: Path, baseline2_file: Path):
    """Compare two baseline results."""
    with open(baseline1_file) as f:
        baseline1 = json.load(f)
    
    with open(baseline2_file) as f:
        baseline2 = json.load(f)
    
    print(f"Comparing baselines:")
    print(f"  1: {baseline1['timestamp']}")
    print(f"  2: {baseline2['timestamp']}\n")
    
    # Compare numeric metrics
    for test_name in baseline1["tests"]:
        if test_name in baseline2["tests"]:
            print(f"{test_name}:")
            
            test1 = baseline1["tests"][test_name]
            test2 = baseline2["tests"][test_name]
            
            for key in test1:
                if key in test2 and isinstance(test1[key], (int, float)):
                    val1 = test1[key]
                    val2 = test2[key]
                    
                    if val1 > 0:
                        change = ((val2 - val1) / val1) * 100
                        symbol = "+" if change > 0 else ""
                        print(f"  {key}: {val1:.4f} -> {val2:.4f} ({symbol}{change:.1f}%)")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Performance baseline testing")
    parser.add_argument("--compare", nargs=2, help="Compare two baseline files")
    args = parser.parse_args()
    
    if args.compare:
        compare_baselines(Path(args.compare[0]), Path(args.compare[1]))
    else:
        baseline = PerformanceBaseline()
        baseline.run_all_benchmarks()
        baseline.print_summary()