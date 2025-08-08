"""
Cross-platform virtual environment management.
Provides abstraction for virtual environment operations.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import platform
import json

from .platform import PlatformDetector
from .filesystem import PathManager, SafePath


class VirtualEnvManager:
    """Manages Python virtual environments across platforms."""
    
    def __init__(self, venv_path: Optional[Path] = None):
        """Initialize virtual environment manager."""
        self.detector = PlatformDetector()
        self.path_manager = PathManager()
        
        # Default venv path
        if venv_path:
            self.venv_path = SafePath(venv_path)
        else:
            self.venv_path = SafePath.cwd() / "venv"
        
        # Platform-specific paths
        if self.detector.is_windows:
            self.python_path = self.venv_path / "Scripts" / "python.exe"
            self.pip_path = self.venv_path / "Scripts" / "pip.exe"
            self.activation_script = self.venv_path / "Scripts" / "activate.bat"
        else:
            self.python_path = self.venv_path / "bin" / "python"
            self.pip_path = self.venv_path / "bin" / "pip"
            self.activation_script = self.venv_path / "bin" / "activate"
    
    def exists(self) -> bool:
        """Check if virtual environment exists."""
        return self.venv_path.exists() and self.python_path.exists()
    
    def create(self, python_executable: Optional[str] = None, 
               system_site_packages: bool = False) -> bool:
        """Create a new virtual environment."""
        if self.exists():
            return True
        
        # Determine Python executable
        if python_executable is None:
            python_executable = sys.executable
        
        # Build venv command
        cmd = [python_executable, "-m", "venv"]
        
        if system_site_packages:
            cmd.append("--system-site-packages")
        
        cmd.append(str(self.venv_path))
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            
            # Upgrade pip immediately
            self.upgrade_pip()
            
            return True
        except subprocess.CalledProcessError as e:
            print(f"Failed to create virtual environment: {e.stderr}")
            return False
    
    def delete(self) -> bool:
        """Delete the virtual environment."""
        if self.exists():
            try:
                shutil.rmtree(self.venv_path)
                return True
            except Exception as e:
                print(f"Failed to delete virtual environment: {e}")
                return False
        return True
    
    def get_activation_command(self) -> str:
        """Get the command to activate the virtual environment."""
        if self.detector.is_windows:
            return f'"{self.activation_script}"'
        else:
            return f'source "{self.activation_script}"'
    
    def get_python_info(self) -> Dict[str, str]:
        """Get information about the Python in the virtual environment."""
        if not self.exists():
            return {}
        
        cmd = [str(self.python_path), "-c", 
               "import sys, platform; "
               "print(f'{sys.version}|{platform.platform()}|{sys.prefix}')"]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            version, platform_info, prefix = result.stdout.strip().split('|')
            
            return {
                'version': version,
                'platform': platform_info,
                'prefix': prefix,
                'executable': str(self.python_path)
            }
        except:
            return {}
    
    def install_package(self, package: str, upgrade: bool = False) -> bool:
        """Install a package in the virtual environment."""
        if not self.exists():
            return False
        
        cmd = [str(self.pip_path), "install"]
        
        if upgrade:
            cmd.append("--upgrade")
        
        cmd.append(package)
        
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def install_requirements(self, requirements_file: Path) -> bool:
        """Install packages from requirements file."""
        if not self.exists() or not requirements_file.exists():
            return False
        
        cmd = [str(self.pip_path), "install", "-r", str(requirements_file)]
        
        try:
            subprocess.run(cmd, check=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def upgrade_pip(self) -> bool:
        """Upgrade pip to the latest version."""
        return self.install_package("pip", upgrade=True)
    
    def list_packages(self) -> List[Tuple[str, str]]:
        """List installed packages with versions."""
        if not self.exists():
            return []
        
        cmd = [str(self.pip_path), "freeze"]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            packages = []
            
            for line in result.stdout.strip().split('\n'):
                if '==' in line:
                    name, version = line.split('==')
                    packages.append((name, version))
            
            return packages
        except:
            return []
    
    def export_requirements(self, output_file: Path, 
                          dev_packages: bool = False) -> bool:
        """Export current packages to requirements file."""
        if not self.exists():
            return False
        
        cmd = [str(self.pip_path), "freeze"]
        
        if not dev_packages:
            # Filter out development packages
            cmd.extend(["--exclude", "pip", "--exclude", "setuptools", 
                       "--exclude", "wheel"])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            output_file.write_text(result.stdout)
            return True
        except:
            return False
    
    def run_python_code(self, code: str) -> Tuple[str, str, int]:
        """Run Python code in the virtual environment."""
        if not self.exists():
            return "", "Virtual environment not found", 1
        
        cmd = [str(self.python_path), "-c", code]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout, result.stderr, result.returncode
    
    def run_script(self, script_path: Path, args: List[str] = None) -> Tuple[str, str, int]:
        """Run a Python script in the virtual environment."""
        if not self.exists() or not script_path.exists():
            return "", "Script or virtual environment not found", 1
        
        cmd = [str(self.python_path), str(script_path)]
        
        if args:
            cmd.extend(args)
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout, result.stderr, result.returncode
    
    def get_env_vars(self) -> Dict[str, str]:
        """Get environment variables for the virtual environment."""
        env = os.environ.copy()
        
        # Update PATH
        if self.detector.is_windows:
            scripts_dir = str(self.venv_path / "Scripts")
            env['PATH'] = f"{scripts_dir};{env.get('PATH', '')}"
        else:
            bin_dir = str(self.venv_path / "bin")
            env['PATH'] = f"{bin_dir}:{env.get('PATH', '')}"
        
        # Set VIRTUAL_ENV
        env['VIRTUAL_ENV'] = str(self.venv_path)
        
        # Update Python-related vars
        env['PYTHONHOME'] = ''  # Clear PYTHONHOME
        
        return env
    
    def is_active(self) -> bool:
        """Check if this virtual environment is currently active."""
        return os.environ.get('VIRTUAL_ENV') == str(self.venv_path)
    
    def verify_packages(self, required_packages: Dict[str, str]) -> Dict[str, bool]:
        """Verify that required packages are installed with correct versions."""
        if not self.exists():
            return {pkg: False for pkg in required_packages}
        
        installed = dict(self.list_packages())
        results = {}
        
        for package, required_version in required_packages.items():
            if package in installed:
                # Simple version check (could be enhanced)
                results[package] = installed[package] >= required_version
            else:
                results[package] = False
        
        return results
    
    def create_activation_script(self, output_path: Path) -> None:
        """Create a custom activation script with additional setup."""
        if self.detector.is_windows:
            script_content = f'''@echo off
call "{self.activation_script}"
set AURIEL_AI_VENV={self.venv_path}
echo Virtual environment activated: %VIRTUAL_ENV%
'''
        else:
            script_content = f'''#!/bin/bash
source "{self.activation_script}"
export AURIEL_AI_VENV="{self.venv_path}"
echo "Virtual environment activated: $VIRTUAL_ENV"
'''
        
        output_path.write_text(script_content)
        
        if not self.detector.is_windows:
            os.chmod(output_path, 0o755)