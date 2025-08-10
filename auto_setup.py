#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auriel AI Auto Setup Script
===========================

Run this before starting the server for the first time:
    python auto_setup.py
    
Then start the server:
    python infrastructure\scripts\cross-platform\ai\auriel_real_server.py

This script ensures everything is properly configured and ready to run.
"""

import os
import sys
import subprocess
import importlib
import shutil
import logging
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any
import time
import platform

# Set UTF-8 encoding for Windows compatibility
if sys.platform.startswith('win'):
    import locale
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('auto_setup.log')
    ]
)
logger = logging.getLogger(__name__)

class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

class SetupValidator:
    """Validates and sets up Auriel AI environment"""
    
    def __init__(self):
        self.root_path = Path(__file__).parent.absolute()
        self.setup_status = {
            'python_dependencies': False,
            'directories': False,
            'ffmpeg': False,
            'gpu_available': False,
            'ai_systems': False,
            'configuration': False
        }
        self.errors = []
        self.warnings = []
        
    def print_header(self, title: str):
        """Print a formatted header"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}{title.center(60)}{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.END}\n")
        
    def print_success(self, message: str):
        """Print success message"""
        print(f"{Colors.GREEN}[OK] {message}{Colors.END}")
        
    def print_error(self, message: str):
        """Print error message"""
        print(f"{Colors.RED}[ERROR] {message}{Colors.END}")
        self.errors.append(message)
        
    def print_warning(self, message: str):
        """Print warning message"""
        print(f"{Colors.YELLOW}[WARN] {message}{Colors.END}")
        self.warnings.append(message)
        
    def print_info(self, message: str):
        """Print info message"""
        print(f"{Colors.BLUE}[INFO] {message}{Colors.END}")
        
    def check_python_version(self) -> bool:
        """Check if Python version is compatible"""
        version = sys.version_info
        if version.major < 3 or (version.major == 3 and version.minor < 8):
            self.print_error(f"Python 3.8+ required. Current: {version.major}.{version.minor}")
            return False
        self.print_success(f"Python version: {version.major}.{version.minor}.{version.micro}")
        return True
        
    def check_pip(self) -> bool:
        """Check if pip is available"""
        try:
            import pip
            self.print_success("pip is available")
            return True
        except ImportError:
            self.print_error("pip is not installed")
            return False
            
    def install_dependencies(self) -> bool:
        """Install Python dependencies from requirements.txt"""
        requirements_file = self.root_path / "requirements.txt"
        constraints_file = self.root_path / "constraints.txt"
        
        if not requirements_file.exists():
            self.print_error("requirements.txt not found")
            return False
            
        # Create a filtered requirements file without problematic optional packages
        filtered_requirements = self.root_path / "requirements_filtered.txt"
        try:
            with open(requirements_file, 'r') as f:
                lines = f.readlines()
            
            # Filter out problematic packages
            problematic_packages = [
                'detectron2>=0.6',  # Not available for all Python versions
                'nemo-toolkit[all]>=1.22.0',  # Heavy optional package
                'open3d>=0.18.0',  # Optional 3D processing
                'wandb>=0.16.0'  # Optional experiment tracking
            ]
            
            filtered_lines = []
            for line in lines:
                line = line.strip()
                if not any(pkg in line for pkg in problematic_packages):
                    filtered_lines.append(line + '\n')
                else:
                    self.print_info(f"Skipping optional package: {line}")
            
            # Write filtered requirements
            with open(filtered_requirements, 'w') as f:
                f.writelines(filtered_lines)
                
            # Check if constraints file exists
            constraint_args = []
            if constraints_file.exists():
                constraint_args = ["-c", str(constraints_file)]
                self.print_info("Using constraints.txt for dependency resolution")
            
            # Install dependencies with error tolerance
            self.print_info("Installing Python dependencies... (this may take a while)")
            
            # First try with filtered requirements
            cmd = [sys.executable, "-m", "pip", "install", "-r", str(filtered_requirements)] + constraint_args
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout
            )
            
            if result.returncode == 0:
                self.print_success("Core dependencies installed successfully")
                # Clean up filtered file
                filtered_requirements.unlink()
                return True
            else:
                self.print_warning(f"Some dependency issues occurred: {result.stderr}")
                
                # Try installing critical packages individually
                critical_packages = [
                    'fastapi>=0.104.0',
                    'uvicorn>=0.24.0',
                    'torch>=2.0.0',
                    'transformers>=4.30.0',
                    'opencv-python>=4.8.0',
                    'redis>=4.5.0',
                    'psycopg2-binary>=2.9.0',
                    'ffmpeg-python>=0.2.0',
                    'openai-whisper>=20230314'
                ]
                
                self.print_info("Installing critical packages individually...")
                failed_critical = []
                
                for package in critical_packages:
                    try:
                        cmd = [sys.executable, "-m", "pip", "install", package]
                        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                        if result.returncode == 0:
                            self.print_success(f"Installed: {package}")
                        else:
                            failed_critical.append(package)
                            self.print_error(f"Failed to install: {package}")
                    except Exception as e:
                        failed_critical.append(package)
                        self.print_error(f"Error installing {package}: {e}")
                
                # Clean up filtered file
                if filtered_requirements.exists():
                    filtered_requirements.unlink()
                    
                # Return True if most critical packages installed
                return len(failed_critical) <= 2
                
        except subprocess.TimeoutExpired:
            self.print_error("Dependency installation timed out")
            return False
        except Exception as e:
            self.print_error(f"Error installing dependencies: {e}")
            return False
        finally:
            # Clean up filtered file if it exists
            if filtered_requirements.exists():
                filtered_requirements.unlink()
            
    def validate_critical_imports(self) -> bool:
        """Validate that critical packages can be imported"""
        critical_packages = [
            'numpy', 'torch', 'transformers', 'fastapi', 'uvicorn',
            'opencv', 'redis', 'psycopg2', 'ffmpeg', 'whisper'
        ]
        
        failed_imports = []
        
        for package in critical_packages:
            try:
                if package == 'opencv':
                    import cv2
                elif package == 'ffmpeg':
                    import ffmpeg
                elif package == 'psycopg2':
                    import psycopg2
                else:
                    importlib.import_module(package)
                self.print_success(f"{package}")
            except ImportError as e:
                failed_imports.append(package)
                self.print_error(f"{package}: {e}")
                
        if failed_imports:
            self.print_error(f"Failed to import: {', '.join(failed_imports)}")
            return False
        return True
        
    def create_required_directories(self) -> bool:
        """Create all required directories"""
        required_dirs = [
            'storage',
            'storage/uploads',
            'storage/processed',
            'storage/clips',
            'storage/thumbnails',
            'storage/temp',
            'static',
            'static/uploads',
            'clips',
            'logs',
            'config/development',
            'config/production',
            'tests/validation',
            'video_processing',
            'auriel_video_processing'
        ]
        
        created_dirs = []
        
        for dir_path in required_dirs:
            full_path = self.root_path / dir_path
            if not full_path.exists():
                try:
                    full_path.mkdir(parents=True, exist_ok=True)
                    created_dirs.append(dir_path)
                    self.print_success(f"Created directory: {dir_path}")
                except Exception as e:
                    self.print_error(f"Failed to create {dir_path}: {e}")
                    return False
            else:
                self.print_info(f"Directory exists: {dir_path}")
                
        if created_dirs:
            self.print_success(f"Created {len(created_dirs)} directories")
        return True
        
    def check_ffmpeg(self) -> Tuple[bool, str]:
        """Check if FFmpeg is installed and accessible"""
        try:
            result = subprocess.run(['ffmpeg', '-version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                self.print_success(f"FFmpeg found: {version_line}")
                return True, version_line
            else:
                self.print_error("FFmpeg found but returned error")
                return False, result.stderr
        except FileNotFoundError:
            self.print_error("FFmpeg not found in PATH")
            return False, "FFmpeg not installed"
        except subprocess.TimeoutExpired:
            self.print_error("FFmpeg check timed out")
            return False, "Timeout"
        except Exception as e:
            self.print_error(f"Error checking FFmpeg: {e}")
            return False, str(e)
            
    def check_gpu_availability(self) -> Dict[str, Any]:
        """Check GPU availability for AI acceleration"""
        gpu_info = {
            'cuda_available': False,
            'cuda_version': None,
            'gpu_count': 0,
            'gpu_names': [],
            'pytorch_cuda': False
        }
        
        try:
            import torch
            gpu_info['pytorch_cuda'] = torch.cuda.is_available()
            if gpu_info['pytorch_cuda']:
                gpu_info['cuda_available'] = True
                gpu_info['gpu_count'] = torch.cuda.device_count()
                gpu_info['cuda_version'] = torch.version.cuda
                gpu_info['gpu_names'] = [torch.cuda.get_device_name(i) 
                                       for i in range(gpu_info['gpu_count'])]
                
                self.print_success(f"CUDA available: {gpu_info['gpu_count']} GPU(s)")
                for i, name in enumerate(gpu_info['gpu_names']):
                    self.print_success(f"  GPU {i}: {name}")
            else:
                self.print_warning("CUDA not available - using CPU mode")
                
        except ImportError:
            self.print_warning("PyTorch not available for GPU check")
        except Exception as e:
            self.print_warning(f"GPU check failed: {e}")
            
        return gpu_info
        
    def create_ai_system_placeholders(self) -> bool:
        """Create placeholder AI system files if needed"""
        ai_systems_dir = self.root_path / 'src' / 'backend' / 'agents' / 'ai_ml'
        
        # Core AI system directories that should exist
        ai_directories = [
            'subtitle_intelligence',
            'video_processing'
        ]
        
        for ai_dir in ai_directories:
            dir_path = ai_systems_dir / ai_dir
            if not dir_path.exists():
                try:
                    dir_path.mkdir(parents=True, exist_ok=True)
                    
                    # Create __init__.py
                    init_file = dir_path / '__init__.py'
                    if not init_file.exists():
                        init_file.write_text('"""AI system placeholder"""')
                        
                    self.print_success(f"Created AI system directory: {ai_dir}")
                except Exception as e:
                    self.print_error(f"Failed to create AI system {ai_dir}: {e}")
                    return False
            else:
                self.print_info(f"AI system exists: {ai_dir}")
                
        return True
        
    def create_configuration_files(self) -> bool:
        """Create basic configuration files"""
        configs = {
            '.env.example': """# Auriel AI Environment Variables
DATABASE_URL=postgresql://user:password@localhost:5432/auriel
REDIS_URL=redis://localhost:6379
SECRET_KEY=your-secret-key-here
DEBUG=true
ENVIRONMENT=development
""",
            'config/development/.gitkeep': '',
            'config/production/.gitkeep': ''
        }
        
        for config_path, content in configs.items():
            full_path = self.root_path / config_path
            if not full_path.exists():
                try:
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                    full_path.write_text(content)
                    self.print_success(f"Created config: {config_path}")
                except Exception as e:
                    self.print_error(f"Failed to create {config_path}: {e}")
                    return False
            else:
                self.print_info(f"Config exists: {config_path}")
                
        return True
        
    def run_basic_health_checks(self) -> bool:
        """Run basic health checks on key components"""
        self.print_info("Running basic health checks...")
        
        checks = [
            ("Core imports", self.validate_critical_imports),
            ("FFmpeg", lambda: self.check_ffmpeg()[0]),
        ]
        
        all_passed = True
        for check_name, check_func in checks:
            try:
                if check_func():
                    self.print_success(f"{check_name} check passed")
                else:
                    self.print_error(f"{check_name} check failed")
                    all_passed = False
            except Exception as e:
                self.print_error(f"{check_name} check error: {e}")
                all_passed = False
                
        return all_passed
        
    def display_system_info(self):
        """Display system information"""
        self.print_header("SYSTEM INFORMATION")
        
        print(f"Platform: {platform.system()} {platform.release()}")
        print(f"Architecture: {platform.architecture()[0]}")
        print(f"Python: {sys.version.split()[0]}")
        print(f"Working Directory: {self.root_path}")
        
        # Check available memory
        try:
            import psutil
            memory = psutil.virtual_memory()
            print(f"Memory: {memory.total // (1024**3):.1f} GB total, {memory.available // (1024**3):.1f} GB available")
        except ImportError:
            print("Memory info: Not available (psutil not installed)")
            
    def generate_setup_report(self) -> Dict[str, Any]:
        """Generate a comprehensive setup report"""
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            'platform': platform.system(),
            'setup_status': self.setup_status.copy(),
            'errors': self.errors.copy(),
            'warnings': self.warnings.copy(),
            'gpu_info': self.check_gpu_availability()
        }
        
        # Save report
        report_file = self.root_path / 'setup_report.json'
        try:
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            self.print_success(f"Setup report saved: {report_file}")
        except Exception as e:
            self.print_warning(f"Failed to save setup report: {e}")
            
        return report
        
    def run_full_setup(self, skip_dependencies: bool = False) -> bool:
        """Run the complete setup process"""
        self.print_header("AURIEL AI AUTO SETUP")
        
        # System info
        self.display_system_info()
        
        # Step 1: Check Python and pip
        self.print_header("STEP 1: PYTHON ENVIRONMENT")
        if not self.check_python_version() or not self.check_pip():
            return False
            
        # Step 2: Install dependencies
        if skip_dependencies:
            self.print_header("STEP 2: DEPENDENCIES (SKIPPED)")
            self.print_info("Dependency installation skipped (--skip-deps flag)")
            self.setup_status['python_dependencies'] = True  # Assume dependencies are OK
        else:
            self.print_header("STEP 2: DEPENDENCIES")
            self.setup_status['python_dependencies'] = self.install_dependencies()
        
        # Step 3: Create directories
        self.print_header("STEP 3: DIRECTORY STRUCTURE")
        self.setup_status['directories'] = self.create_required_directories()
        
        # Step 4: Check FFmpeg
        self.print_header("STEP 4: FFMPEG VALIDATION")
        self.setup_status['ffmpeg'] = self.check_ffmpeg()[0]
        
        # Step 5: GPU check
        self.print_header("STEP 5: GPU ACCELERATION")
        gpu_info = self.check_gpu_availability()
        self.setup_status['gpu_available'] = gpu_info['cuda_available']
        
        # Step 6: AI systems
        self.print_header("STEP 6: AI SYSTEMS")
        self.setup_status['ai_systems'] = self.create_ai_system_placeholders()
        
        # Step 7: Configuration
        self.print_header("STEP 7: CONFIGURATION")
        self.setup_status['configuration'] = self.create_configuration_files()
        
        # Step 8: Health checks
        self.print_header("STEP 8: HEALTH CHECKS")
        health_ok = self.run_basic_health_checks()
        
        # Generate report
        self.print_header("SETUP SUMMARY")
        report = self.generate_setup_report()
        
        # Display summary
        success_count = sum(1 for status in self.setup_status.values() if status)
        total_count = len(self.setup_status)
        
        print(f"\nSetup Status: {success_count}/{total_count} components ready")
        
        for component, status in self.setup_status.items():
            status_icon = "[OK]" if status else "[ERROR]"
            status_color = Colors.GREEN if status else Colors.RED
            print(f"{status_color}{status_icon} {component.replace('_', ' ').title()}{Colors.END}")
            
        if self.errors:
            print(f"\n{Colors.RED}Errors ({len(self.errors)}):{Colors.END}")
            for error in self.errors:
                print(f"  • {error}")
                
        if self.warnings:
            print(f"\n{Colors.YELLOW}Warnings ({len(self.warnings)}):{Colors.END}")
            for warning in self.warnings:
                print(f"  • {warning}")
                
        # Final status
        all_critical_ready = (
            self.setup_status['python_dependencies'] and
            self.setup_status['directories'] and
            self.setup_status['ffmpeg'] and
            self.setup_status['configuration']
        )
        
        if all_critical_ready:
            print(f"\n{Colors.GREEN}[SUCCESS] Auriel AI is ready to run!{Colors.END}")
            print(f"{Colors.GREEN}Start the server with:{Colors.END}")
            print(f"{Colors.CYAN}python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py{Colors.END}")
        else:
            print(f"\n{Colors.RED}[FAIL] Setup incomplete. Please fix the errors above.{Colors.END}")
            
        return all_critical_ready

def main():
    """Main setup function"""
    # Check for help flag first
    if "--help" in sys.argv or "-h" in sys.argv:
        print("""
Auriel AI Auto Setup Script
===========================

Usage: python auto_setup.py [options]

Options:
  --help, -h       Show this help message
  --skip-deps      Skip dependency installation (for faster testing)
  --fast           Same as --skip-deps

This script will:
1. Check Python environment
2. Install required dependencies
3. Create necessary directories  
4. Validate FFmpeg installation
5. Check GPU availability
6. Set up AI system placeholders
7. Create configuration files
8. Run health checks

After successful setup, you can start the server with:
  python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py
        """)
        return 0
        
    print("Auriel AI Auto Setup Starting...")
    
    # Check for command line flags
    skip_deps = "--skip-deps" in sys.argv or "--fast" in sys.argv
    
    try:
        validator = SetupValidator()
        success = validator.run_full_setup(skip_dependencies=skip_deps)
        
        # Ask if user wants to start server
        if success:
            try:
                response = input(f"\n{Colors.GREEN}Setup complete! Start the server now? (y/N): {Colors.END}").lower()
                if response in ['y', 'yes']:
                    server_script = Path(__file__).parent / 'infrastructure' / 'scripts' / 'cross-platform' / 'ai' / 'auriel_real_server.py'
                    if server_script.exists():
                        print(f"{Colors.BLUE}Starting Auriel AI server...{Colors.END}")
                        os.execv(sys.executable, [sys.executable, str(server_script)])
                    else:
                        print(f"{Colors.RED}Server script not found: {server_script}{Colors.END}")
            except (EOFError, KeyboardInterrupt):
                print(f"\n{Colors.BLUE}You can start the server manually with:{Colors.END}")
                print(f"{Colors.CYAN}python infrastructure\\scripts\\cross-platform\\ai\\auriel_real_server.py{Colors.END}")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Setup interrupted by user{Colors.END}")
        return 1
    except Exception as e:
        print(f"\n{Colors.RED}Setup failed with error: {e}{Colors.END}")
        logger.exception("Setup failed")
        return 1

if __name__ == "__main__":
    exit(main())