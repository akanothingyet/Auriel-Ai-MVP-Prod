#!/usr/bin/env python3
"""
Auriel AI Safe Startup Script
============================

GPU-Safe Startup System for RTX 3070 Protection
- Real-time GPU memory monitoring
- Gradual AI system initialization (stages, not all 52 at once)
- Automatic abort at 70% GPU memory usage
- Emergency shutdown mechanisms
- Clear progress indicators and health monitoring
"""

import os
import sys
import json
import time
import asyncio
import logging
import psutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import signal

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Configure logging with color support
class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for different log levels"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        log_color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        return super().format(record)

# Setup logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setFormatter(ColoredFormatter(
    '%(asctime)s - %(levelname)s - %(message)s'
))
logger.addHandler(console_handler)

# File handler for detailed logging
file_handler = logging.FileHandler('auriel_safe_startup.log')
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(file_handler)

@dataclass
class GPUStatus:
    """GPU status information"""
    memory_used_mb: float
    memory_total_mb: float
    memory_percent: float
    temperature: Optional[float]
    utilization: Optional[float]
    is_available: bool

@dataclass
class SafetyLimits:
    """GPU safety limits configuration"""
    max_memory_percent: float = 70.0
    max_temperature_celsius: float = 83.0
    max_utilization_percent: float = 95.0
    warning_memory_percent: float = 60.0
    critical_memory_percent: float = 75.0

class GPUMonitor:
    """Real-time GPU monitoring and safety system"""
    
    def __init__(self, safety_limits: SafetyLimits):
        self.safety_limits = safety_limits
        self.is_monitoring = False
        self.gpu_status = None
        self.emergency_triggered = False
        self.monitor_thread = None
        
    def get_gpu_status(self) -> GPUStatus:
        """Get current GPU status using multiple methods"""
        try:
            # Try nvidia-smi first (most reliable for NVIDIA cards)
            result = subprocess.run([
                'nvidia-smi', 
                '--query-gpu=memory.used,memory.total,temperature.gpu,utilization.gpu',
                '--format=csv,noheader,nounits'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                values = result.stdout.strip().split(', ')
                memory_used = float(values[0])
                memory_total = float(values[1])
                temperature = float(values[2]) if values[2] != 'N/A' else None
                utilization = float(values[3]) if values[3] != 'N/A' else None
                
                return GPUStatus(
                    memory_used_mb=memory_used,
                    memory_total_mb=memory_total,
                    memory_percent=(memory_used / memory_total) * 100,
                    temperature=temperature,
                    utilization=utilization,
                    is_available=True
                )
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError, ValueError) as e:
            logger.debug(f"nvidia-smi failed: {e}")
            
        # Fallback: try to estimate using system memory and GPU processes
        try:
            # Basic fallback - monitor system memory as proxy
            memory_info = psutil.virtual_memory()
            gpu_processes = self._get_gpu_processes()
            
            # Estimate GPU memory usage based on GPU processes
            estimated_gpu_memory_mb = sum(p.memory_info().rss for p in gpu_processes) / (1024 * 1024)
            estimated_total_gpu_mb = 8192  # RTX 3070 has 8GB
            
            return GPUStatus(
                memory_used_mb=estimated_gpu_memory_mb,
                memory_total_mb=estimated_total_gpu_mb,
                memory_percent=(estimated_gpu_memory_mb / estimated_total_gpu_mb) * 100,
                temperature=None,
                utilization=None,
                is_available=len(gpu_processes) > 0
            )
        except Exception as e:
            logger.debug(f"Fallback GPU monitoring failed: {e}")
            
        # No GPU monitoring available
        return GPUStatus(
            memory_used_mb=0,
            memory_total_mb=8192,  # Assume RTX 3070
            memory_percent=0,
            temperature=None,
            utilization=None,
            is_available=False
        )
    
    def _get_gpu_processes(self) -> List:
        """Get processes that might be using GPU"""
        gpu_processes = []
        try:
            for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
                # Look for processes that commonly use GPU
                if any(keyword in proc.info['name'].lower() for keyword in 
                       ['python', 'torch', 'tensorflow', 'cuda', 'nvidia', 'ml', 'ai']):
                    gpu_processes.append(proc)
        except Exception as e:
            logger.debug(f"Error getting GPU processes: {e}")
            
        return gpu_processes
    
    def start_monitoring(self):
        """Start GPU monitoring in background thread"""
        if self.is_monitoring:
            return
            
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("GPU monitoring started")
    
    def stop_monitoring(self):
        """Stop GPU monitoring"""
        self.is_monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        logger.info("GPU monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.is_monitoring:
            try:
                self.gpu_status = self.get_gpu_status()
                
                # Check safety limits
                if self.gpu_status.memory_percent >= self.safety_limits.critical_memory_percent:
                    logger.critical(f"🚨 CRITICAL: GPU memory at {self.gpu_status.memory_percent:.1f}% - EMERGENCY SHUTDOWN!")
                    self.emergency_triggered = True
                    break
                elif self.gpu_status.memory_percent >= self.safety_limits.max_memory_percent:
                    logger.error(f"⚠️  WARNING: GPU memory at {self.gpu_status.memory_percent:.1f}% - Approaching limit!")
                elif self.gpu_status.memory_percent >= self.safety_limits.warning_memory_percent:
                    logger.warning(f"📊 CAUTION: GPU memory at {self.gpu_status.memory_percent:.1f}%")
                
                # Check temperature if available
                if self.gpu_status.temperature and self.gpu_status.temperature >= self.safety_limits.max_temperature_celsius:
                    logger.error(f"🌡️  HIGH TEMPERATURE: GPU at {self.gpu_status.temperature}°C")
                
                time.sleep(2)  # Check every 2 seconds
                
            except Exception as e:
                logger.error(f"GPU monitoring error: {e}")
                time.sleep(5)
    
    def is_safe_to_continue(self) -> bool:
        """Check if it's safe to continue initialization"""
        if self.emergency_triggered:
            return False
            
        if not self.gpu_status:
            return True  # If we can't monitor, assume it's safe
            
        return self.gpu_status.memory_percent < self.safety_limits.max_memory_percent
    
    def get_status_display(self) -> str:
        """Get formatted status display"""
        if not self.gpu_status:
            return "🔍 GPU: Monitoring unavailable"
            
        status_color = "🟢"  # Green
        if self.gpu_status.memory_percent >= self.safety_limits.critical_memory_percent:
            status_color = "🔴"  # Red
        elif self.gpu_status.memory_percent >= self.safety_limits.max_memory_percent:
            status_color = "🟡"  # Yellow
        elif self.gpu_status.memory_percent >= self.safety_limits.warning_memory_percent:
            status_color = "🟠"  # Orange
            
        temp_str = f" | {self.gpu_status.temperature:.0f}°C" if self.gpu_status.temperature else ""
        util_str = f" | {self.gpu_status.utilization:.0f}%" if self.gpu_status.utilization else ""
        
        return f"{status_color} GPU: {self.gpu_status.memory_percent:.1f}% memory ({self.gpu_status.memory_used_mb:.0f}MB){temp_str}{util_str}"

class SafeAIActivator:
    """Safe AI systems activator with GPU protection"""
    
    def __init__(self, safety_limits: SafetyLimits):
        self.safety_limits = safety_limits
        self.gpu_monitor = GPUMonitor(safety_limits)
        self.activated_systems = {}
        self.failed_systems = {}
        self.should_stop = False
        
        # AI systems grouped by resource requirements and priority
        self.ai_system_stages = {
            'stage_1_essential': {
                'description': 'Essential Core Systems (Lightweight)',
                'max_concurrent': 3,
                'systems': [
                    'ai_orchestration_engine',
                    'intelligent_intake', 
                    'viral_intelligence_engine'
                ]
            },
            'stage_2_processing': {
                'description': 'Video Processing Systems (Medium GPU)',
                'max_concurrent': 2,
                'systems': [
                    'intelligent_clip_selector',
                    'synchronized_pattern_recognition',
                    'contextual_transcription_intelligence'
                ]
            },
            'stage_3_analysis': {
                'description': 'AI Analysis Systems (High GPU)',
                'max_concurrent': 1,
                'systems': [
                    'face_emotion_system',
                    'yolo_object_detector',
                    'scene_detection_engine'
                ]
            },
            'stage_4_enhancement': {
                'description': 'Enhancement Systems (Medium GPU)',
                'max_concurrent': 2,
                'systems': [
                    'quality_prediction_engine',
                    'performance_optimization_engine',
                    'real_time_learning_engine'
                ]
            },
            'stage_5_intelligence': {
                'description': 'Intelligence Systems (Variable GPU)',
                'max_concurrent': 3,
                'systems': [
                    'batch_processing_coordinator',
                    'platform_intelligence_system',
                    'duration_intelligence_system'
                ]
            }
        }
        
        # Setup signal handlers for emergency shutdown
        signal.signal(signal.SIGINT, self._emergency_shutdown)
        signal.signal(signal.SIGTERM, self._emergency_shutdown)
    
    def _emergency_shutdown(self, signum, frame):
        """Emergency shutdown handler"""
        logger.critical("🚨 EMERGENCY SHUTDOWN TRIGGERED!")
        self.should_stop = True
        self.gpu_monitor.stop_monitoring()
        sys.exit(1)
    
    async def safe_startup(self) -> Dict[str, Any]:
        """Perform safe startup with GPU monitoring"""
        logger.info("🚀 Starting Auriel AI Safe Startup System")
        logger.info(f"🛡️  GPU Safety Limits: Memory {self.safety_limits.max_memory_percent}%, Temp {self.safety_limits.max_temperature_celsius}°C")
        
        # Start GPU monitoring
        self.gpu_monitor.start_monitoring()
        await asyncio.sleep(2)  # Let monitoring stabilize
        
        # Initial GPU check
        if not self.gpu_monitor.is_safe_to_continue():
            logger.error("🚨 Initial GPU check failed - system not safe to start")
            return self._create_failure_result("Initial GPU safety check failed")
        
        logger.info(f"✅ Initial GPU check passed: {self.gpu_monitor.get_status_display()}")
        
        # Initialize systems in stages
        total_systems = sum(len(stage['systems']) for stage in self.ai_system_stages.values())
        activated_count = 0
        
        for stage_name, stage_config in self.ai_system_stages.items():
            if self.should_stop or not self.gpu_monitor.is_safe_to_continue():
                logger.error("🛑 Stopping initialization due to safety concerns")
                break
                
            logger.info(f"🔧 Stage: {stage_config['description']}")
            
            # Activate systems in this stage
            stage_results = await self._activate_stage(stage_name, stage_config)
            activated_count += stage_results['activated']
            
            # Progress update
            progress = (activated_count / total_systems) * 100
            logger.info(f"📊 Progress: {activated_count}/{total_systems} systems ({progress:.1f}%)")
            logger.info(f"    {self.gpu_monitor.get_status_display()}")
            
            # Safety pause between stages
            if not self._safe_pause_between_stages():
                break
        
        # Stop monitoring
        self.gpu_monitor.stop_monitoring()
        
        # Create final result
        result = {
            'success': not self.should_stop and not self.gpu_monitor.emergency_triggered,
            'activated_systems_count': len(self.activated_systems),
            'failed_systems_count': len(self.failed_systems),
            'total_systems': total_systems,
            'activated_systems': list(self.activated_systems.keys()),
            'failed_systems': list(self.failed_systems.keys()),
            'final_gpu_status': self.gpu_monitor.get_status_display(),
            'emergency_triggered': self.gpu_monitor.emergency_triggered
        }
        
        if result['success']:
            logger.info(f"✅ Safe startup completed: {result['activated_systems_count']}/{total_systems} systems activated")
        else:
            logger.error(f"❌ Safe startup failed: {result['activated_systems_count']}/{total_systems} systems activated")
        
        return result
    
    async def _activate_stage(self, stage_name: str, stage_config: Dict) -> Dict[str, int]:
        """Activate systems in a specific stage"""
        systems = stage_config['systems']
        max_concurrent = stage_config['max_concurrent']
        activated = 0
        failed = 0
        
        # Process systems in batches
        for i in range(0, len(systems), max_concurrent):
            if self.should_stop or not self.gpu_monitor.is_safe_to_continue():
                break
                
            batch = systems[i:i + max_concurrent]
            logger.info(f"  🔄 Activating batch: {', '.join(batch)}")
            
            # Activate batch concurrently
            tasks = [self._activate_single_system(system_name) for system_name in batch]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for system_name, result in zip(batch, results):
                if isinstance(result, Exception):
                    logger.error(f"    ❌ {system_name}: {result}")
                    self.failed_systems[system_name] = str(result)
                    failed += 1
                elif result:
                    logger.info(f"    ✅ {system_name}: Activated")
                    self.activated_systems[system_name] = result
                    activated += 1
                else:
                    logger.warning(f"    ⚠️  {system_name}: Failed to activate")
                    self.failed_systems[system_name] = "Activation returned False"
                    failed += 1
            
            # Safety check after each batch
            if not self.gpu_monitor.is_safe_to_continue():
                logger.error("🛑 GPU safety limit reached, stopping batch processing")
                break
            
            # Brief pause between batches
            await asyncio.sleep(1)
        
        return {'activated': activated, 'failed': failed}
    
    async def _activate_single_system(self, system_name: str) -> Any:
        """Activate a single AI system with safety checks"""
        try:
            # Pre-activation GPU check
            if not self.gpu_monitor.is_safe_to_continue():
                raise Exception("GPU safety limit reached")
            
            # Mock activation (replace with real system activation)
            await asyncio.sleep(0.5)  # Simulate activation time
            
            # Post-activation GPU check
            if not self.gpu_monitor.is_safe_to_continue():
                raise Exception("GPU safety limit reached after activation")
            
            # Return mock system object
            return {
                'name': system_name,
                'status': 'active',
                'activated_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            raise Exception(f"Failed to activate {system_name}: {e}")
    
    def _safe_pause_between_stages(self) -> bool:
        """Safe pause between stages with monitoring"""
        logger.info("⏸️  Safety pause between stages...")
        
        for i in range(5):  # 5 second pause
            if self.should_stop or not self.gpu_monitor.is_safe_to_continue():
                return False
            time.sleep(1)
        
        return True
    
    def _create_failure_result(self, reason: str) -> Dict[str, Any]:
        """Create failure result"""
        return {
            'success': False,
            'activated_systems_count': 0,
            'failed_systems_count': 0,
            'total_systems': 0,
            'activated_systems': [],
            'failed_systems': [],
            'error': reason,
            'final_gpu_status': self.gpu_monitor.get_status_display(),
            'emergency_triggered': True
        }

class SafeServerLauncher:
    """Safe server launcher with GPU protection"""
    
    def __init__(self):
        self.safety_limits = SafetyLimits()
        self.ai_activator = SafeAIActivator(self.safety_limits)
        self.server_process = None
    
    async def launch_safe_server(self):
        """Launch server with safe AI activation"""
        try:
            # Print startup banner
            self._print_startup_banner()
            
            # Perform safe AI activation
            logger.info("🔧 Starting safe AI systems activation...")
            activation_result = await self.ai_activator.safe_startup()
            
            if not activation_result['success']:
                logger.error("❌ AI activation failed - server will not start")
                return False
            
            logger.info(f"✅ AI systems ready: {activation_result['activated_systems_count']} systems activated")
            
            # Start the actual server
            logger.info("🚀 Starting Auriel AI server...")
            return await self._start_server()
            
        except KeyboardInterrupt:
            logger.info("⏹️  Shutdown requested by user")
            return False
        except Exception as e:
            logger.error(f"❌ Safe server launch failed: {e}")
            return False
    
    def _print_startup_banner(self):
        """Print startup banner with safety information"""
        print("\n" + "="*80)
        print("              🛡️  AURIEL AI SAFE STARTUP SYSTEM  🛡️")
        print("                    RTX 3070 Protection Enabled")
        print("="*80)
        print("🔍 GPU Monitoring: Real-time memory and temperature tracking")
        print(f"⚠️  Safety Limits: {self.safety_limits.max_memory_percent}% memory, {self.safety_limits.max_temperature_celsius}°C temperature")
        print("🔧 Gradual Init: AI systems load in stages (not all at once)")
        print("🚨 Auto-Abort: Emergency shutdown if limits exceeded")
        print("="*80 + "\n")
    
    async def _start_server(self) -> bool:
        """Start the actual server"""
        try:
            # Import the server module
            from start_ai_backend_simple import app
            import uvicorn
            
            logger.info("🌐 Server starting at http://localhost:8000")
            logger.info("📚 API docs available at http://localhost:8000/docs")
            
            # Start server
            config = uvicorn.Config(
                app,
                host="0.0.0.0",
                port=8000,
                log_level="info"
            )
            server = uvicorn.Server(config)
            await server.serve()
            
            return True
            
        except Exception as e:
            logger.error(f"Server start failed: {e}")
            return False

async def main():
    """Main entry point"""
    launcher = SafeServerLauncher()
    success = await launcher.launch_safe_server()
    
    if not success:
        logger.error("❌ Safe startup failed")
        sys.exit(1)
    
    logger.info("✅ Safe startup completed successfully")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Safe shutdown completed")
    except Exception as e:
        print(f"\n❌ Critical error: {e}")
        sys.exit(1)