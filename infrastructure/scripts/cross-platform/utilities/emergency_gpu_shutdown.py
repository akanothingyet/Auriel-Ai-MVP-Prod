#!/usr/bin/env python3
"""
Emergency GPU Shutdown System
============================

Emergency system to immediately terminate all GPU processes if needed.
Use this if the safe startup system fails or GPU overload is detected.
"""

import os
import sys
import psutil
import subprocess
import time
from typing import List, Dict

def get_gpu_processes() -> List[Dict]:
    """Get all processes that might be using GPU"""
    gpu_processes = []
    
    # Common GPU-using process names
    gpu_keywords = [
        'python', 'torch', 'tensorflow', 'cuda', 'nvidia',
        'ml', 'ai', 'pytorch', 'keras', 'opencv',
        'ffmpeg', 'blender', 'unity', 'unreal'
    ]
    
    try:
        for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
            proc_name = proc.info['name'].lower()
            
            # Check if process might be using GPU
            if any(keyword in proc_name for keyword in gpu_keywords):
                gpu_processes.append({
                    'pid': proc.info['pid'],
                    'name': proc.info['name'],
                    'memory_mb': proc.info['memory_info'].rss / (1024 * 1024)
                })
    except Exception as e:
        print(f"Error scanning processes: {e}")
    
    return gpu_processes

def get_nvidia_processes() -> List[Dict]:
    """Get processes using NVIDIA GPU via nvidia-smi"""
    nvidia_processes = []
    
    try:
        result = subprocess.run([
            'nvidia-smi', 'pmon', '-c', '1', '-s', 'um'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            for line in lines[2:]:  # Skip header lines
                if line.strip() and not line.startswith('#'):
                    parts = line.split()
                    if len(parts) >= 5:
                        try:
                            nvidia_processes.append({
                                'pid': int(parts[1]),
                                'name': parts[4],
                                'gpu_memory_mb': parts[2] if parts[2] != '-' else '0'
                            })
                        except (ValueError, IndexError):
                            continue
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("nvidia-smi not available or timeout")
    
    return nvidia_processes

def emergency_shutdown():
    """Perform emergency shutdown of GPU processes"""
    print("🚨 EMERGENCY GPU SHUTDOWN INITIATED 🚨")
    print("=" * 50)
    
    # Get current GPU status
    try:
        result = subprocess.run([
            'nvidia-smi', '--query-gpu=memory.used,memory.total,temperature.gpu',
            '--format=csv,noheader,nounits'
        ], capture_output=True, text=True, timeout=5)
        
        if result.returncode == 0:
            values = result.stdout.strip().split(', ')
            memory_used = float(values[0])
            memory_total = float(values[1])
            temperature = values[2]
            memory_percent = (memory_used / memory_total) * 100
            
            print(f"📊 Current GPU Status:")
            print(f"   Memory: {memory_used:.0f}MB / {memory_total:.0f}MB ({memory_percent:.1f}%)")
            print(f"   Temperature: {temperature}°C")
            print()
    except Exception as e:
        print(f"⚠️  Could not read GPU status: {e}")
    
    # Find GPU processes
    print("🔍 Scanning for GPU processes...")
    gpu_processes = get_gpu_processes()
    nvidia_processes = get_nvidia_processes()
    
    # Combine and deduplicate
    all_processes = {}
    
    for proc in gpu_processes:
        all_processes[proc['pid']] = proc
    
    for proc in nvidia_processes:
        if proc['pid'] in all_processes:
            all_processes[proc['pid']]['nvidia_memory'] = proc['gpu_memory_mb']
        else:
            all_processes[proc['pid']] = proc
    
    if not all_processes:
        print("✅ No GPU processes found")
        return
    
    print(f"📋 Found {len(all_processes)} potential GPU processes:")
    for pid, proc in all_processes.items():
        memory_info = f"{proc.get('memory_mb', 0):.0f}MB" if 'memory_mb' in proc else "Unknown"
        nvidia_info = f" (GPU: {proc.get('nvidia_memory', 'N/A')}MB)" if 'nvidia_memory' in proc else ""
        print(f"   PID {pid}: {proc['name']} - {memory_info}{nvidia_info}")
    
    print()
    response = input("❓ Terminate these processes? (y/N): ").lower().strip()
    
    if response != 'y':
        print("❌ Emergency shutdown cancelled")
        return
    
    # Terminate processes
    print("🛑 Terminating GPU processes...")
    terminated = 0
    failed = 0
    
    for pid, proc in all_processes.items():
        try:
            process = psutil.Process(pid)
            
            # Try graceful termination first
            print(f"   Terminating PID {pid} ({proc['name']})...")
            process.terminate()
            
            # Wait up to 5 seconds for graceful shutdown
            try:
                process.wait(timeout=5)
                terminated += 1
                print(f"   ✅ PID {pid} terminated gracefully")
            except psutil.TimeoutExpired:
                # Force kill if graceful termination fails
                print(f"   🔨 Force killing PID {pid}...")
                process.kill()
                process.wait(timeout=2)
                terminated += 1
                print(f"   💀 PID {pid} force killed")
                
        except psutil.NoSuchProcess:
            print(f"   ⚠️  PID {pid} already terminated")
        except psutil.AccessDenied:
            print(f"   ❌ Access denied for PID {pid}")
            failed += 1
        except Exception as e:
            print(f"   ❌ Failed to terminate PID {pid}: {e}")
            failed += 1
    
    print()
    print(f"📊 Emergency shutdown summary:")
    print(f"   ✅ Terminated: {terminated} processes")
    print(f"   ❌ Failed: {failed} processes")
    
    # Wait and check GPU status again
    if terminated > 0:
        print("⏳ Waiting 5 seconds for GPU memory to clear...")
        time.sleep(5)
        
        try:
            result = subprocess.run([
                'nvidia-smi', '--query-gpu=memory.used,memory.total',
                '--format=csv,noheader,nounits'
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                values = result.stdout.strip().split(', ')
                memory_used = float(values[0])
                memory_total = float(values[1])
                memory_percent = (memory_used / memory_total) * 100
                
                print(f"📊 Post-shutdown GPU Status:")
                print(f"   Memory: {memory_used:.0f}MB / {memory_total:.0f}MB ({memory_percent:.1f}%)")
                
                if memory_percent < 50:
                    print("✅ GPU memory usage returned to safe levels")
                elif memory_percent < 70:
                    print("⚠️  GPU memory still elevated but safer")
                else:
                    print("🚨 WARNING: GPU memory still high - may need system restart")
        except Exception as e:
            print(f"⚠️  Could not read post-shutdown GPU status: {e}")
    
    print()
    print("🚨 EMERGENCY SHUTDOWN COMPLETE 🚨")

if __name__ == "__main__":
    try:
        emergency_shutdown()
    except KeyboardInterrupt:
        print("\n⏹️  Emergency shutdown cancelled by user")
    except Exception as e:
        print(f"\n❌ Emergency shutdown failed: {e}")
        sys.exit(1)