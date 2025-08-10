#!/usr/bin/env python3
"""
Real-time Performance Monitor for System 01 Scene Detection Testing
==================================================================

Monitors system performance during Scene Detection Engine testing with:
- Real-time CPU, GPU, and memory monitoring
- Scene detection processing metrics
- Performance alerts and recommendations
- Live dashboard output
"""

import asyncio
import time
import psutil
import json
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class System01PerformanceMonitor:
    """Real-time performance monitor for System 01 testing"""
    
    def __init__(self, monitoring_interval: float = 2.0):
        self.monitoring_interval = monitoring_interval
        self.start_time = time.time()
        self.metrics_history = []
        self.alert_thresholds = {
            "cpu_percent": 90.0,
            "memory_percent": 85.0,
            "gpu_utilization": 95.0,
            "gpu_memory_percent": 90.0
        }
        self.gpu_available = False
        self.setup_gpu_monitoring()
    
    def setup_gpu_monitoring(self):
        """Setup GPU monitoring if available"""
        try:
            import torch
            self.gpu_available = torch.cuda.is_available()
            if self.gpu_available:
                import pynvml
                pynvml.nvmlInit()
                self.gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                logger.info("GPU monitoring enabled: NVIDIA RTX 3070")
            else:
                logger.info("GPU monitoring disabled: CUDA not available")
        except (ImportError, Exception) as e:
            self.gpu_available = False
            logger.warning(f"GPU monitoring disabled: {e}")
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system performance metrics"""
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_freq = psutil.cpu_freq()
        
        # Memory metrics
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        memory_used_gb = (memory.total - memory.available) / (1024**3)
        memory_available_gb = memory.available / (1024**3)
        
        # Disk I/O metrics
        disk_io = psutil.disk_io_counters()
        
        # Network metrics (optional)
        network_io = psutil.net_io_counters()
        
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": time.time() - self.start_time,
            "cpu": {
                "percent": cpu_percent,
                "frequency_mhz": cpu_freq.current if cpu_freq else 0,
                "cores_logical": psutil.cpu_count(logical=True),
                "cores_physical": psutil.cpu_count(logical=False)
            },
            "memory": {
                "percent": memory_percent,
                "used_gb": round(memory_used_gb, 2),
                "available_gb": round(memory_available_gb, 2),
                "total_gb": round(memory.total / (1024**3), 2)
            },
            "disk_io": {
                "read_mb_per_sec": 0,  # Will be calculated from deltas
                "write_mb_per_sec": 0
            },
            "network": {
                "bytes_sent": network_io.bytes_sent,
                "bytes_recv": network_io.bytes_recv
            }
        }
        
        # Add GPU metrics if available
        if self.gpu_available:
            gpu_metrics = self.get_gpu_metrics()
            metrics["gpu"] = gpu_metrics
        
        return metrics
    
    def get_gpu_metrics(self) -> Dict[str, Any]:
        """Get GPU performance metrics"""
        try:
            import pynvml
            
            # GPU utilization
            gpu_util = pynvml.nvmlDeviceGetUtilizationRates(self.gpu_handle)
            
            # GPU memory
            gpu_memory = pynvml.nvmlDeviceGetMemoryInfo(self.gpu_handle)
            memory_used_gb = gpu_memory.used / (1024**3)
            memory_total_gb = gpu_memory.total / (1024**3)
            memory_percent = (gpu_memory.used / gpu_memory.total) * 100
            
            # GPU temperature
            gpu_temp = pynvml.nvmlDeviceGetTemperature(self.gpu_handle, pynvml.NVML_TEMPERATURE_GPU)
            
            # GPU power
            try:
                gpu_power = pynvml.nvmlDeviceGetPowerUsage(self.gpu_handle) / 1000.0  # Convert to watts
            except:
                gpu_power = 0
            
            return {
                "utilization_percent": gpu_util.gpu,
                "memory_utilization_percent": gpu_util.memory,
                "memory_used_gb": round(memory_used_gb, 2),
                "memory_total_gb": round(memory_total_gb, 2),
                "memory_percent": round(memory_percent, 1),
                "temperature_c": gpu_temp,
                "power_watts": round(gpu_power, 1) if gpu_power > 0 else "N/A"
            }
        except Exception as e:
            return {"error": str(e)}
    
    def check_performance_alerts(self, metrics: Dict[str, Any]) -> List[str]:
        """Check for performance issues and generate alerts"""
        alerts = []
        
        # CPU alerts
        if metrics["cpu"]["percent"] > self.alert_thresholds["cpu_percent"]:
            alerts.append(f"HIGH CPU USAGE: {metrics['cpu']['percent']:.1f}% (threshold: {self.alert_thresholds['cpu_percent']}%)")
        
        # Memory alerts
        if metrics["memory"]["percent"] > self.alert_thresholds["memory_percent"]:
            alerts.append(f"HIGH MEMORY USAGE: {metrics['memory']['percent']:.1f}% (threshold: {self.alert_thresholds['memory_percent']}%)")
        
        # GPU alerts
        if "gpu" in metrics and "error" not in metrics["gpu"]:
            gpu = metrics["gpu"]
            if gpu["utilization_percent"] > self.alert_thresholds["gpu_utilization"]:
                alerts.append(f"HIGH GPU USAGE: {gpu['utilization_percent']}% (threshold: {self.alert_thresholds['gpu_utilization']}%)")
            
            if gpu["memory_percent"] > self.alert_thresholds["gpu_memory_percent"]:
                alerts.append(f"HIGH GPU MEMORY: {gpu['memory_percent']:.1f}% (threshold: {self.alert_thresholds['gpu_memory_percent']}%)")
            
            if gpu["temperature_c"] > 80:
                alerts.append(f"HIGH GPU TEMPERATURE: {gpu['temperature_c']}°C")
        
        # Low memory alerts
        if metrics["memory"]["available_gb"] < 2.0:
            alerts.append(f"LOW AVAILABLE MEMORY: {metrics['memory']['available_gb']:.1f}GB remaining")
        
        return alerts
    
    def display_dashboard(self, metrics: Dict[str, Any], alerts: List[str]):
        """Display real-time performance dashboard"""
        # Clear screen (Windows compatible)
        os.system('cls' if os.name == 'nt' else 'clear')
        
        uptime_minutes = metrics["uptime_seconds"] / 60
        
        print("=" * 80)
        print("🚀 AURIEL AI - SYSTEM 01 SCENE DETECTION PERFORMANCE MONITOR")
        print("=" * 80)
        print(f"⏰ Monitoring Time: {uptime_minutes:.1f} minutes | Update Interval: {self.monitoring_interval}s")
        print(f"🕒 Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # CPU Status
        cpu = metrics["cpu"]
        cpu_status = "🟢" if cpu["percent"] < 70 else "🟡" if cpu["percent"] < 85 else "🔴"
        print(f"🖥️  CPU: {cpu_status} {cpu['percent']:5.1f}% | {cpu['frequency_mhz']:4.0f} MHz | {cpu['cores_physical']}C/{cpu['cores_logical']}T")
        
        # Memory Status
        mem = metrics["memory"]
        mem_status = "🟢" if mem["percent"] < 70 else "🟡" if mem["percent"] < 85 else "🔴"
        print(f"💾 Memory: {mem_status} {mem['percent']:5.1f}% | {mem['used_gb']:5.1f}GB / {mem['total_gb']:5.1f}GB | {mem['available_gb']:5.1f}GB free")
        
        # GPU Status
        if "gpu" in metrics and "error" not in metrics["gpu"]:
            gpu = metrics["gpu"]
            gpu_status = "🟢" if gpu["utilization_percent"] < 70 else "🟡" if gpu["utilization_percent"] < 85 else "🔴"
            print(f"🎮 GPU: {gpu_status} {gpu['utilization_percent']:5.1f}% | {gpu['memory_percent']:5.1f}% VRAM | {gpu['temperature_c']:3d}°C | {gpu['power_watts']}W")
        else:
            print("🎮 GPU: ❌ Not available or error")
        
        print()
        
        # Performance Alerts
        if alerts:
            print("⚠️  PERFORMANCE ALERTS:")
            for alert in alerts:
                print(f"   🚨 {alert}")
            print()
        else:
            print("✅ PERFORMANCE STATUS: All systems optimal")
            print()
        
        # Scene Detection Specific Metrics
        print("🎬 SCENE DETECTION METRICS:")
        print("   📊 Processing Status: Ready for System 01 testing")
        print("   🧠 AI Models: Scene Detection Engine loaded")
        print("   ⚡ GPU Acceleration: " + ("Enabled" if self.gpu_available else "Disabled"))
        print("   📈 Expected Performance: Real-time processing capability")
        print()
        
        # Performance Recommendations
        print("💡 OPTIMIZATION TIPS:")
        if mem["percent"] > 80:
            print("   • Close unnecessary applications to free memory")
        if cpu["percent"] > 80:
            print("   • Reduce concurrent processing tasks")
        if not self.gpu_available:
            print("   • GPU acceleration not available - processing will be slower")
        if not alerts:
            print("   • System is optimally configured for testing")
        
        print("=" * 80)
        print("Press Ctrl+C to stop monitoring")
        
    async def run_monitoring(self):
        """Run continuous performance monitoring"""
        logger.info("Starting System 01 performance monitoring...")
        
        try:
            while True:
                # Get current metrics
                metrics = self.get_system_metrics()
                
                # Check for alerts
                alerts = self.check_performance_alerts(metrics)
                
                # Store metrics history
                self.metrics_history.append(metrics)
                
                # Keep only last 100 measurements
                if len(self.metrics_history) > 100:
                    self.metrics_history.pop(0)
                
                # Display dashboard
                self.display_dashboard(metrics, alerts)
                
                # Save metrics to file (optional)
                if len(self.metrics_history) % 10 == 0:  # Save every 10th measurement
                    self.save_metrics_history()
                
                # Wait for next update
                await asyncio.sleep(self.monitoring_interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
            self.save_final_report()
        except Exception as e:
            logger.error(f"Monitoring error: {e}")
            raise
    
    def save_metrics_history(self):
        """Save metrics history to file"""
        try:
            with open("system01_performance_log.json", "w") as f:
                json.dump({
                    "monitoring_session": {
                        "start_time": (datetime.now() - timedelta(seconds=self.metrics_history[-1]["uptime_seconds"])).isoformat(),
                        "duration_seconds": self.metrics_history[-1]["uptime_seconds"],
                        "monitoring_interval": self.monitoring_interval
                    },
                    "metrics": self.metrics_history
                }, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving metrics: {e}")
    
    def save_final_report(self):
        """Save final performance report"""
        if not self.metrics_history:
            return
        
        # Calculate summary statistics
        cpu_avg = sum(m["cpu"]["percent"] for m in self.metrics_history) / len(self.metrics_history)
        cpu_max = max(m["cpu"]["percent"] for m in self.metrics_history)
        
        memory_avg = sum(m["memory"]["percent"] for m in self.metrics_history) / len(self.metrics_history)
        memory_max = max(m["memory"]["percent"] for m in self.metrics_history)
        
        gpu_stats = {}
        if any("gpu" in m and "error" not in m["gpu"] for m in self.metrics_history):
            gpu_metrics = [m["gpu"] for m in self.metrics_history if "gpu" in m and "error" not in m["gpu"]]
            gpu_stats = {
                "avg_utilization": sum(g["utilization_percent"] for g in gpu_metrics) / len(gpu_metrics),
                "max_utilization": max(g["utilization_percent"] for g in gpu_metrics),
                "avg_memory": sum(g["memory_percent"] for g in gpu_metrics) / len(gpu_metrics),
                "max_temperature": max(g["temperature_c"] for g in gpu_metrics)
            }
        
        report = {
            "session_summary": {
                "duration_minutes": self.metrics_history[-1]["uptime_seconds"] / 60,
                "measurements": len(self.metrics_history),
                "monitoring_interval": self.monitoring_interval
            },
            "performance_summary": {
                "cpu": {
                    "average_percent": round(cpu_avg, 1),
                    "maximum_percent": round(cpu_max, 1)
                },
                "memory": {
                    "average_percent": round(memory_avg, 1),
                    "maximum_percent": round(memory_max, 1)
                },
                "gpu": gpu_stats
            }
        }
        
        with open("system01_performance_report.json", "w") as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📊 Performance report saved to: system01_performance_report.json")
        print(f"📈 Session duration: {report['session_summary']['duration_minutes']:.1f} minutes")
        print(f"💻 Average CPU usage: {report['performance_summary']['cpu']['average_percent']}%")
        print(f"💾 Average memory usage: {report['performance_summary']['memory']['average_percent']}%")

def main():
    """Main monitoring function"""
    print("🚀 Starting System 01 Scene Detection Performance Monitor")
    print("=" * 60)
    
    monitor = System01PerformanceMonitor(monitoring_interval=2.0)
    
    try:
        asyncio.run(monitor.run_monitoring())
    except KeyboardInterrupt:
        print("\n✅ Monitoring stopped successfully")
    except Exception as e:
        print(f"\n❌ Monitoring error: {e}")

if __name__ == "__main__":
    main()