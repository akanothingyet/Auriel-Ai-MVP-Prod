#!/usr/bin/env python3
"""
Cross-Environment Compatibility Ensurer
=======================================

Ensures AI dependencies work across different environments (macOS, Linux, Windows).
Handles platform-specific installation quirks and compatibility issues.
"""

import os
import sys
import platform
import subprocess
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CrossEnvironmentManager:
    """Manages cross-platform compatibility for AI system dependencies."""
    
    def __init__(self):
        self.platform = platform.system()
        self.arch = platform.machine()
        self.python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        
        logger.info(f"Detected platform: {self.platform} {self.arch}")
        logger.info(f"Python version: {self.python_version}")
    
    def setup_platform_specific_requirements(self) -> bool:
        """Setup platform-specific requirements and configurations."""
        try:
            if self.platform == "Darwin":  # macOS
                return self._setup_macos()
            elif self.platform == "Linux":
                return self._setup_linux()
            elif self.platform == "Windows":
                return self._setup_windows()
            else:
                logger.warning(f"Unsupported platform: {self.platform}")
                return True  # Continue anyway
        except Exception as e:
            logger.error(f"Platform setup failed: {e}")
            return False
    
    def _setup_macos(self) -> bool:
        """Setup macOS-specific requirements."""
        logger.info("Setting up macOS environment...")
        
        # Check for Homebrew
        if not self._command_exists("brew"):
            logger.warning("Homebrew not found. Some packages may fail to install.")
            logger.info("Install Homebrew: /bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"")
        else:
            # Install system dependencies via Homebrew
            brew_packages = [
                "cmake",
                "ffmpeg", 
                "tesseract",
                "pkg-config",
                "libffi",
                "openssl",
                "jpeg",
                "libpng",
                "libtiff",
                "giflib",
                "librsvg",
                "python-tk"
            ]
            
            for package in brew_packages:
                self._run_command(["brew", "install", package], ignore_errors=True)
        
        # Set environment variables for compilation
        os.environ["LDFLAGS"] = "-L/opt/homebrew/lib -L/usr/local/lib"
        os.environ["CPPFLAGS"] = "-I/opt/homebrew/include -I/usr/local/include"
        os.environ["PKG_CONFIG_PATH"] = "/opt/homebrew/lib/pkgconfig:/usr/local/lib/pkgconfig"
        
        # Apple Silicon specific adjustments
        if self.arch == "arm64":
            logger.info("Configuring for Apple Silicon (M1/M2)")
            os.environ["ARCHFLAGS"] = "-arch arm64"
            
            # Use Rosetta for x86_64 packages if needed
            self._install_rosetta_if_needed()
        
        return True
    
    def _setup_linux(self) -> bool:
        """Setup Linux-specific requirements."""
        logger.info("Setting up Linux environment...")
        
        # Detect Linux distribution
        distro = self._detect_linux_distro()
        logger.info(f"Detected Linux distribution: {distro}")
        
        if distro in ["ubuntu", "debian"]:
            return self._setup_debian_based()
        elif distro in ["centos", "rhel", "fedora"]:
            return self._setup_redhat_based()
        else:
            logger.warning(f"Unknown Linux distribution: {distro}")
            return self._setup_generic_linux()
    
    def _setup_debian_based(self) -> bool:
        """Setup Debian/Ubuntu-based systems."""
        apt_packages = [
            "build-essential",
            "cmake",
            "pkg-config",
            "libatlas-base-dev",
            "liblapack-dev",
            "libblas-dev",
            "libhdf5-serial-dev",
            "libhdf5-dev",
            "libhdf5-103",
            "python3-dev",
            "python3-pip",
            "python3-setuptools",
            "python3-wheel",
            "libjpeg-dev",
            "libpng-dev",
            "libtiff-dev",
            "libavcodec-dev",
            "libavformat-dev",
            "libswscale-dev",
            "libgtk-3-dev",
            "libcanberra-gtk-module",
            "libcanberra-gtk3-module",
            "libopenexr-dev",
            "libgstreamer-plugins-base1.0-dev",
            "libgstreamer1.0-dev",
            "ffmpeg",
            "tesseract-ocr",
            "tesseract-ocr-eng",
            "libgl1-mesa-glx",
            "libglib2.0-0"
        ]
        
        # Update package list
        self._run_command(["sudo", "apt-get", "update"], ignore_errors=True)
        
        # Install packages
        for package in apt_packages:
            self._run_command(["sudo", "apt-get", "install", "-y", package], ignore_errors=True)
        
        return True
    
    def _setup_redhat_based(self) -> bool:
        """Setup RedHat/CentOS/Fedora-based systems."""
        if self._command_exists("dnf"):
            package_manager = "dnf"
        elif self._command_exists("yum"):
            package_manager = "yum"
        else:
            logger.error("No suitable package manager found (dnf/yum)")
            return False
        
        rpm_packages = [
            "gcc",
            "gcc-c++",
            "cmake",
            "pkgconfig",
            "atlas-devel",
            "lapack-devel",
            "blas-devel",
            "hdf5-devel",
            "python3-devel",
            "python3-pip",
            "python3-setuptools",
            "python3-wheel",
            "libjpeg-turbo-devel",
            "libpng-devel",
            "libtiff-devel",
            "ffmpeg",
            "ffmpeg-devel",
            "tesseract",
            "opencv-devel",
            "gtk3-devel"
        ]
        
        for package in rpm_packages:
            self._run_command(["sudo", package_manager, "install", "-y", package], ignore_errors=True)
        
        return True
    
    def _setup_generic_linux(self) -> bool:
        """Generic Linux setup when distribution is unknown."""
        logger.info("Setting up generic Linux environment...")
        
        # Set common environment variables
        os.environ["CFLAGS"] = "-I/usr/include -I/usr/local/include"
        os.environ["LDFLAGS"] = "-L/usr/lib -L/usr/local/lib"
        
        return True
    
    def _setup_windows(self) -> bool:
        """Setup Windows-specific requirements."""
        logger.info("Setting up Windows environment...")
        
        # Check for Visual Studio Build Tools
        if not self._has_visual_studio_build_tools():
            logger.warning("Visual Studio Build Tools not detected.")
            logger.info("Install from: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        
        # Check for chocolatey
        if self._command_exists("choco"):
            choco_packages = [
                "cmake",
                "ffmpeg", 
                "tesseract",
                "git",
                "7zip"
            ]
            
            for package in choco_packages:
                self._run_command(["choco", "install", "-y", package], ignore_errors=True)
        else:
            logger.warning("Chocolatey not found. Some packages may need manual installation.")
        
        # Windows-specific pip flags
        os.environ["PIP_USER"] = "false"  # Avoid user installs that can cause issues
        
        return True
    
    def install_platform_specific_packages(self) -> bool:
        """Install packages with platform-specific handling."""
        logger.info("Installing platform-specific Python packages...")
        
        if self.platform == "Darwin":
            return self._install_macos_packages()
        elif self.platform == "Linux":
            return self._install_linux_packages()
        elif self.platform == "Windows":
            return self._install_windows_packages()
        
        return True
    
    def _install_macos_packages(self) -> bool:
        """Install macOS-specific package versions."""
        # For dlib compilation on macOS
        if not self._run_command(["pip", "install", "--upgrade", "cmake"], ignore_errors=True):
            logger.warning("Failed to install/upgrade cmake via pip")
        
        # Install dlib with proper flags
        dlib_command = [
            "pip", "install", "--upgrade", 
            "--global-option=build_ext",
            "--global-option=-I/opt/homebrew/include",
            "--global-option=-L/opt/homebrew/lib",
            "dlib>=19.24.0"
        ]
        
        if not self._run_command(dlib_command, ignore_errors=True):
            # Fallback to simple installation
            self._run_command(["pip", "install", "--upgrade", "dlib>=19.24.0"], ignore_errors=True)
        
        return True
    
    def _install_linux_packages(self) -> bool:
        """Install Linux-specific package versions."""
        # Pre-install numpy and cython for better compatibility
        self._run_command(["pip", "install", "--upgrade", "numpy", "cython"], ignore_errors=True)
        
        # Install dlib with system dependencies
        if not self._run_command(["pip", "install", "--upgrade", "dlib>=19.24.0"], ignore_errors=True):
            logger.warning("dlib installation failed, this may cause issues with face recognition")
        
        return True
    
    def _install_windows_packages(self) -> bool:
        """Install Windows-specific package versions."""
        # Use pre-compiled wheels when possible
        windows_packages = [
            "cmake>=3.24.0",
            "dlib>=19.24.0",  # Usually has pre-compiled wheels
            "torch>=2.0.0",
            "torchvision>=0.15.0",
            "torchaudio>=2.0.0",
        ]
        
        for package in windows_packages:
            self._run_command(["pip", "install", "--upgrade", package], ignore_errors=True)
        
        return True
    
    def create_environment_script(self) -> str:
        """Create platform-specific environment setup script."""
        script_name = f"setup_environment_{self.platform.lower()}.sh"
        script_path = Path(__file__).parent / script_name
        
        if self.platform == "Darwin":
            script_content = self._generate_macos_script()
        elif self.platform == "Linux":
            script_content = self._generate_linux_script()
        elif self.platform == "Windows":
            script_name = f"setup_environment_{self.platform.lower()}.bat"
            script_path = Path(__file__).parent / script_name
            script_content = self._generate_windows_script()
        else:
            return ""
        
        with open(script_path, 'w') as f:
            f.write(script_content)
        
        # Make script executable on Unix-like systems
        if self.platform in ["Darwin", "Linux"]:
            os.chmod(script_path, 0o755)
        
        logger.info(f"Environment setup script created: {script_path}")
        return str(script_path)
    
    def _generate_macos_script(self) -> str:
        """Generate macOS setup script."""
        return '''#!/bin/bash
# macOS Environment Setup for Auriel AI

echo "Setting up macOS environment for Auriel AI..."

# Install Homebrew if not present
if ! command -v brew &> /dev/null; then
    echo "Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

# Install system dependencies
brew install cmake ffmpeg tesseract pkg-config libffi openssl jpeg libpng libtiff giflib librsvg python-tk

# Set environment variables
export LDFLAGS="-L/opt/homebrew/lib -L/usr/local/lib"
export CPPFLAGS="-I/opt/homebrew/include -I/usr/local/include"
export PKG_CONFIG_PATH="/opt/homebrew/lib/pkgconfig:/usr/local/lib/pkgconfig"

# Apple Silicon specific
if [[ $(uname -m) == "arm64" ]]; then
    export ARCHFLAGS="-arch arm64"
fi

echo "macOS environment setup complete!"
'''
    
    def _generate_linux_script(self) -> str:
        """Generate Linux setup script."""
        return '''#!/bin/bash
# Linux Environment Setup for Auriel AI

echo "Setting up Linux environment for Auriel AI..."

# Detect package manager and install dependencies
if command -v apt-get &> /dev/null; then
    echo "Detected Debian/Ubuntu system"
    sudo apt-get update
    sudo apt-get install -y build-essential cmake pkg-config libatlas-base-dev \\
        liblapack-dev libblas-dev libhdf5-serial-dev python3-dev python3-pip \\
        libjpeg-dev libpng-dev libtiff-dev libavcodec-dev libavformat-dev \\
        libswscale-dev libgtk-3-dev ffmpeg tesseract-ocr libgl1-mesa-glx
elif command -v dnf &> /dev/null; then
    echo "Detected Fedora system"
    sudo dnf install -y gcc gcc-c++ cmake pkgconfig atlas-devel lapack-devel \\
        blas-devel hdf5-devel python3-devel python3-pip libjpeg-turbo-devel \\
        libpng-devel libtiff-devel ffmpeg ffmpeg-devel tesseract opencv-devel gtk3-devel
elif command -v yum &> /dev/null; then
    echo "Detected RHEL/CentOS system"
    sudo yum install -y gcc gcc-c++ cmake pkgconfig atlas-devel lapack-devel \\
        blas-devel hdf5-devel python3-devel python3-pip libjpeg-turbo-devel \\
        libpng-devel libtiff-devel ffmpeg tesseract opencv-devel gtk3-devel
else
    echo "Unknown package manager - manual installation may be required"
fi

echo "Linux environment setup complete!"
'''
    
    def _generate_windows_script(self) -> str:
        """Generate Windows setup script."""
        return '''@echo off
REM Windows Environment Setup for Auriel AI

echo Setting up Windows environment for Auriel AI...

REM Check for chocolatey
where choco >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Chocolatey not found. Please install from https://chocolatey.org/install
) else (
    echo Installing packages via Chocolatey...
    choco install -y cmake ffmpeg tesseract git 7zip
)

REM Check for Visual Studio Build Tools
where cl >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Visual Studio Build Tools not found
    echo Please install from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
)

echo Windows environment setup complete!
pause
'''
    
    def _detect_linux_distro(self) -> str:
        """Detect Linux distribution."""
        try:
            with open('/etc/os-release', 'r') as f:
                for line in f:
                    if line.startswith('ID='):
                        return line.split('=')[1].strip().strip('"')
        except:
            pass
        
        # Fallback methods
        if Path('/etc/debian_version').exists():
            return 'debian'
        elif Path('/etc/redhat-release').exists():
            return 'rhel'
        elif Path('/etc/fedora-release').exists():
            return 'fedora'
        
        return 'unknown'
    
    def _command_exists(self, command: str) -> bool:
        """Check if a command exists in PATH."""
        return subprocess.call(
            ["which", command] if self.platform != "Windows" else ["where", command],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        ) == 0
    
    def _run_command(self, command: List[str], ignore_errors: bool = False) -> bool:
        """Run a system command."""
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=300)
            if result.returncode != 0 and not ignore_errors:
                logger.error(f"Command failed: {' '.join(command)}")
                logger.error(f"Error: {result.stderr}")
                return False
            return True
        except Exception as e:
            if not ignore_errors:
                logger.error(f"Command execution failed: {e}")
            return False
    
    def _has_visual_studio_build_tools(self) -> bool:
        """Check if Visual Studio Build Tools are available on Windows."""
        return self._command_exists("cl")  # C++ compiler
    
    def _install_rosetta_if_needed(self) -> bool:
        """Install Rosetta 2 for x86_64 compatibility on Apple Silicon."""
        try:
            # Check if Rosetta is already installed
            result = subprocess.run(
                ["arch", "-x86_64", "uname", "-m"], 
                capture_output=True, 
                text=True
            )
            if result.returncode == 0:
                logger.info("Rosetta 2 is available")
                return True
        except:
            pass
        
        # Install Rosetta 2
        logger.info("Installing Rosetta 2 for x86_64 compatibility...")
        return self._run_command([
            "softwareupdate", "--install-rosetta", "--agree-to-license"
        ], ignore_errors=True)


def main():
    """Main cross-environment setup function."""
    manager = CrossEnvironmentManager()
    
    # Setup platform-specific requirements
    if not manager.setup_platform_specific_requirements():
        logger.error("Platform setup failed")
        return False
    
    # Install platform-specific packages
    if not manager.install_platform_specific_packages():
        logger.error("Package installation failed")
        return False
    
    # Create environment setup script
    script_path = manager.create_environment_script()
    if script_path:
        logger.info(f"Environment setup script created: {script_path}")
    
    logger.info("✅ Cross-environment setup completed successfully!")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)