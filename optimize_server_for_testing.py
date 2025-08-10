#!/usr/bin/env python3
"""
Auriel AI Server Performance Optimizer for System 01 Testing
===========================================================

This script optimizes the Auriel server for Scene Detection Engine (System 01) testing by:
- Checking and optimizing system resources
- Pre-warming memory and caches
- Configuring optimal performance settings
- Setting up monitoring for testing
"""

import os
import sys
import psutil
import time
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AurielServerOptimizer:
    """Performance optimizer for Auriel AI Server testing"""
    
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.optimization_results = {}
        self.performance_baseline = {}
        
    def check_system_resources(self) -> Dict[str, Any]:
        """Check current system resources and capabilities"""
        logger.info("Checking system resources...")
        
        # CPU Information
        cpu_count = psutil.cpu_count(logical=False)  # Physical cores
        cpu_count_logical = psutil.cpu_count(logical=True)  # Logical cores
        cpu_freq = psutil.cpu_freq()
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # Memory Information
        memory = psutil.virtual_memory()
        memory_total_gb = memory.total / (1024**3)
        memory_available_gb = memory.available / (1024**3)
        memory_used_percent = memory.percent
        
        # Disk Information
        disk = psutil.disk_usage('.')
        disk_free_gb = disk.free / (1024**3)
        disk_total_gb = disk.total / (1024**3)
        disk_usage_percent = (disk.used / disk.total) * 100
        
        # GPU Check (if available)
        gpu_available = False
        gpu_info = "Not available"
        try:
            import torch
            if torch.cuda.is_available():
                gpu_available = True
                gpu_count = torch.cuda.device_count()
                gpu_info = f"{gpu_count} GPU(s) available - {torch.cuda.get_device_name(0)}"
        except ImportError:
            pass
        
        resources = {
            "cpu": {
                "physical_cores": cpu_count,
                "logical_cores": cpu_count_logical,
                "frequency_mhz": cpu_freq.max if cpu_freq else "Unknown",
                "current_usage_percent": cpu_usage
            },
            "memory": {
                "total_gb": round(memory_total_gb, 2),
                "available_gb": round(memory_available_gb, 2),
                "used_percent": memory_used_percent,
                "recommendation": self._get_memory_recommendation(memory_available_gb)
            },
            "disk": {
                "total_gb": round(disk_total_gb, 2),
                "free_gb": round(disk_free_gb, 2),
                "usage_percent": round(disk_usage_percent, 2)
            },
            "gpu": {
                "available": gpu_available,
                "info": gpu_info
            },
            "timestamp": datetime.now().isoformat()
        }
        
        self.performance_baseline = resources
        logger.info(f"System Resources: {json.dumps(resources, indent=2)}")
        return resources
    
    def _get_memory_recommendation(self, available_gb: float) -> str:
        """Get memory usage recommendations"""
        if available_gb < 4:
            return "WARNING: Low memory. Consider closing other applications."
        elif available_gb < 8:
            return "CAUTION: Moderate memory. Monitor usage during testing."
        else:
            return "OPTIMAL: Sufficient memory for AI processing."
    
    def optimize_environment_variables(self) -> Dict[str, str]:
        """Set optimal environment variables for performance"""
        logger.info("Optimizing environment variables...")
        
        optimizations = {
            # PyTorch optimizations
            "OMP_NUM_THREADS": str(min(psutil.cpu_count(), 8)),  # Optimal thread count
            "MKL_NUM_THREADS": str(min(psutil.cpu_count(), 8)),
            "NUMEXPR_NUM_THREADS": str(min(psutil.cpu_count(), 4)),
            
            # Memory optimizations
            "MALLOC_ARENA_MAX": "4",  # Limit malloc arenas
            "PYTHONHASHSEED": "0",    # Consistent hashing
            
            # CUDA optimizations (if available)
            "CUDA_DEVICE_ORDER": "PCI_BUS_ID",
            "CUDA_VISIBLE_DEVICES": "0",  # Use first GPU
            
            # Suppress warnings for cleaner output
            "TF_CPP_MIN_LOG_LEVEL": "2",
            "PYTHONWARNINGS": "ignore::UserWarning",
            
            # FFmpeg optimizations
            "FFMPEG_BINARY": "ffmpeg",
            "IMAGEIO_FFMPEG_EXE": "ffmpeg",
        }
        
        # Apply optimizations
        for key, value in optimizations.items():
            os.environ[key] = value
            logger.info(f"Set {key}={value}")
        
        return optimizations
    
    def pre_warm_python_imports(self) -> Dict[str, bool]:
        """Pre-warm critical Python imports for faster startup"""
        logger.info("Pre-warming Python imports...")
        
        imports_status = {}
        critical_imports = [
            "numpy",
            "cv2", 
            "torch",
            "scenedetect",
            "fastapi",
            "uvicorn",
            "redis",
            "psutil",
            "json",
            "asyncio"
        ]
        
        for module_name in critical_imports:
            try:
                start_time = time.time()
                __import__(module_name)
                import_time = time.time() - start_time
                imports_status[module_name] = {
                    "success": True,
                    "import_time_ms": round(import_time * 1000, 2)
                }
                logger.info(f"Pre-warmed {module_name} in {import_time*1000:.2f}ms")
            except ImportError as e:
                imports_status[module_name] = {
                    "success": False,
                    "error": str(e)
                }
                logger.warning(f"Failed to import {module_name}: {e}")
        
        return imports_status
    
    def optimize_system_settings(self) -> Dict[str, Any]:
        """Apply system-level optimizations"""
        logger.info("Applying system optimizations...")
        
        optimizations = {}
        
        # Set process priority to high
        try:
            current_process = psutil.Process()
            if sys.platform == "win32":
                current_process.nice(psutil.HIGH_PRIORITY_CLASS)
                optimizations["process_priority"] = "HIGH"
            else:
                current_process.nice(-10)  # Lower nice value = higher priority
                optimizations["process_priority"] = "-10"
        except Exception as e:
            logger.warning(f"Could not set process priority: {e}")
            optimizations["process_priority"] = f"ERROR: {e}"
        
        # Memory optimization suggestions
        memory = psutil.virtual_memory()
        if memory.available < 4 * 1024**3:  # Less than 4GB available
            optimizations["memory_warning"] = "Consider closing other applications"
        
        return optimizations
    
    def create_monitoring_setup(self) -> Dict[str, Any]:
        """Setup performance monitoring for testing"""
        logger.info("Setting up performance monitoring...")
        
        # Check for GPU monitoring capability
        gpu_monitoring = False
        try:
            import torch
            gpu_monitoring = torch.cuda.is_available()
        except ImportError:
            pass
        
        monitoring_config = {
            "cpu_monitoring": True,
            "memory_monitoring": True,
            "gpu_monitoring": gpu_monitoring,
            "disk_monitoring": True,
            "network_monitoring": True,
            "log_level": "INFO",
            "monitoring_interval_seconds": 5,
            "alert_thresholds": {
                "cpu_usage_percent": 90,
                "memory_usage_percent": 85,
                "disk_usage_percent": 95
            }
        }
        
        return monitoring_config
    
    def generate_startup_command(self) -> Dict[str, str]:
        """Generate optimized startup commands"""
        logger.info("Generating optimized startup commands...")
        
        base_server_path = "infrastructure/scripts/cross-platform/ai/auriel_real_server.py"
        
        commands = {
            "basic": f"python {base_server_path}",
            "optimized": f"python -O -W ignore {base_server_path}",
            "with_monitoring": f"python -O -W ignore {base_server_path} --monitoring",
            "debug_mode": f"python {base_server_path} --debug --verbose"
        }
        
        # Windows-specific optimizations
        if sys.platform == "win32":
            for key, cmd in commands.items():
                commands[key] = f"set PYTHONUNBUFFERED=1 && {cmd}"
        
        return commands
    
    def run_optimization(self) -> Dict[str, Any]:
        """Run complete optimization process"""
        logger.info("="*60)
        logger.info("Starting Auriel AI Server Optimization for System 01 Testing")
        logger.info("="*60)
        
        start_time = time.time()
        
        # Step 1: Check system resources
        resources = self.check_system_resources()
        
        # Step 2: Optimize environment
        env_opts = self.optimize_environment_variables()
        
        # Step 3: Pre-warm imports
        import_status = self.pre_warm_python_imports()
        
        # Step 4: System optimizations
        system_opts = self.optimize_system_settings()
        
        # Step 5: Setup monitoring
        monitoring = self.create_monitoring_setup()
        
        # Step 6: Generate startup commands
        startup_commands = self.generate_startup_command()
        
        optimization_time = time.time() - start_time
        
        results = {
            "optimization_completed": True,
            "optimization_time_seconds": round(optimization_time, 2),
            "timestamp": datetime.now().isoformat(),
            "system_resources": resources,
            "environment_optimizations": env_opts,
            "import_pre_warming": import_status,
            "system_optimizations": system_opts,
            "monitoring_config": monitoring,
            "startup_commands": startup_commands,
            "recommendations": self._generate_recommendations()
        }
        
        # Save results to file
        results_file = self.base_path / "optimization_results.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        logger.info("="*60)
        logger.info("Optimization Complete!")
        logger.info("="*60)
        
        return results
    
    def _generate_recommendations(self) -> List[str]:
        """Generate performance recommendations based on system analysis"""
        recommendations = []
        
        memory = psutil.virtual_memory()
        if memory.available < 8 * 1024**3:
            recommendations.append("Consider closing other applications to free memory")
        
        cpu_usage = psutil.cpu_percent(interval=1)
        if cpu_usage > 80:
            recommendations.append("High CPU usage detected - wait for system to stabilize")
        
        try:
            import torch
            if not torch.cuda.is_available():
                recommendations.append("GPU acceleration not available - processing will use CPU only")
        except ImportError:
            recommendations.append("PyTorch not available - install for optimal AI performance")
        
        if not recommendations:
            recommendations.append("System is optimally configured for testing")
        
        return recommendations

def main():
    """Main optimization function"""
    optimizer = AurielServerOptimizer()
    results = optimizer.run_optimization()
    
    print("\n" + "="*60)
    print("AURIEL AI SERVER OPTIMIZATION SUMMARY")
    print("="*60)
    
    # System Resources
    resources = results["system_resources"]
    print(f"CPU: {resources['cpu']['physical_cores']} cores, {resources['cpu']['current_usage_percent']:.1f}% usage")
    print(f"Memory: {resources['memory']['available_gb']:.1f}GB available of {resources['memory']['total_gb']:.1f}GB total")
    print(f"GPU: {resources['gpu']['info']}")
    
    # Import Status
    imports = results["import_pre_warming"]
    successful_imports = sum(1 for imp in imports.values() if imp.get("success", False))
    print(f"Pre-warmed imports: {successful_imports}/{len(imports)} successful")
    
    # Recommendations
    print("\nRecommendations:")
    for rec in results["recommendations"]:
        print(f"• {rec}")
    
    # Startup Commands
    print("\nOptimized Startup Commands:")
    for name, command in results["startup_commands"].items():
        print(f"• {name.title()}: {command}")
    
    print(f"\nOptimization completed in {results['optimization_time_seconds']:.2f} seconds")
    print("Results saved to: optimization_results.json")
    
    return results

if __name__ == "__main__":
    main()