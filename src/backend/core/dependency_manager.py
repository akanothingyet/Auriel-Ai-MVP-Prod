"""
Cross-platform dependency verification and management.
Ensures all required packages are installed and compatible.
"""

import subprocess
import sys
import json
import importlib.metadata
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from packaging import version
import logging

from .platform import PlatformDetector
from .filesystem import PathManager


logger = logging.getLogger(__name__)


@dataclass
class Dependency:
    """Represents a Python package dependency."""
    name: str
    min_version: Optional[str] = None
    max_version: Optional[str] = None
    platform: Optional[str] = None  # 'windows', 'macos', 'linux', or None for all
    optional: bool = False
    description: str = ""
    install_command: Optional[str] = None
    
    def is_platform_specific(self) -> bool:
        """Check if this dependency is platform-specific."""
        return self.platform is not None
    
    def matches_platform(self, current_platform: str) -> bool:
        """Check if this dependency matches the current platform."""
        if self.platform is None:
            return True
        return self.platform.lower() == current_platform.lower()


class DependencyManager:
    """Manages Python package dependencies across platforms."""
    
    # Core dependencies required by all platforms
    CORE_DEPENDENCIES = [
        Dependency("psutil", "5.9.0", description="System and process utilities"),
        Dependency("numpy", "1.24.0", description="Numerical computing"),
        Dependency("requests", "2.31.0", description="HTTP library"),
        Dependency("pyyaml", "6.0", description="YAML parser"),
        Dependency("cryptography", "41.0.0", description="Cryptographic recipes"),
    ]
    
    # Platform-specific dependencies
    PLATFORM_DEPENDENCIES = [
        # Windows-specific
        Dependency("pywin32", "306", platform="windows", 
                  description="Windows API access"),
        Dependency("windows-curses", "2.3.1", platform="windows", optional=True,
                  description="Curses support for Windows"),
        
        # macOS-specific
        Dependency("pyobjc-core", "9.0", platform="macos", optional=True,
                  description="Objective-C bridge"),
        Dependency("pyobjc-framework-Cocoa", "9.0", platform="macos", optional=True,
                  description="Cocoa framework bridge"),
        
        # GPU-specific (optional)
        Dependency("torch", "2.0.0", optional=True,
                  description="PyTorch for ML/GPU operations"),
        Dependency("tensorflow", "2.13.0", optional=True,
                  description="TensorFlow for ML operations"),
        Dependency("pycuda", "2022.2", optional=True, platform="linux",
                  description="CUDA GPU access"),
    ]
    
    def __init__(self):
        """Initialize dependency manager."""
        self.detector = PlatformDetector()
        self.path_manager = PathManager()
        self._installed_cache: Dict[str, str] = {}
        self._missing_dependencies: List[Dependency] = []
        self._incompatible_dependencies: List[Tuple[Dependency, str]] = []
    
    def get_platform_name(self) -> str:
        """Get the current platform name for dependency matching."""
        if self.detector.is_macos:
            return "macos"
        elif self.detector.is_windows:
            return "windows"
        else:
            return "linux"
    
    def get_all_dependencies(self, include_optional: bool = False) -> List[Dependency]:
        """Get all dependencies for the current platform."""
        platform = self.get_platform_name()
        dependencies = []
        
        # Add core dependencies
        dependencies.extend(self.CORE_DEPENDENCIES)
        
        # Add platform-specific dependencies
        for dep in self.PLATFORM_DEPENDENCIES:
            if dep.matches_platform(platform):
                if not dep.optional or include_optional:
                    dependencies.append(dep)
        
        return dependencies
    
    def get_installed_version(self, package_name: str) -> Optional[str]:
        """Get the installed version of a package."""
        # Check cache first
        if package_name in self._installed_cache:
            return self._installed_cache[package_name]
        
        try:
            version_str = importlib.metadata.version(package_name)
            self._installed_cache[package_name] = version_str
            return version_str
        except importlib.metadata.PackageNotFoundError:
            return None
    
    def check_dependency(self, dep: Dependency) -> Tuple[bool, Optional[str]]:
        """Check if a dependency is satisfied."""
        installed_version = self.get_installed_version(dep.name)
        
        if installed_version is None:
            return False, "Not installed"
        
        # Parse versions
        installed = version.parse(installed_version)
        
        # Check minimum version
        if dep.min_version:
            min_ver = version.parse(dep.min_version)
            if installed < min_ver:
                return False, f"Version {installed_version} < required {dep.min_version}"
        
        # Check maximum version
        if dep.max_version:
            max_ver = version.parse(dep.max_version)
            if installed > max_ver:
                return False, f"Version {installed_version} > maximum {dep.max_version}"
        
        return True, installed_version
    
    def verify_all_dependencies(self, include_optional: bool = False) -> Dict[str, Any]:
        """Verify all dependencies and return a comprehensive report."""
        self._missing_dependencies = []
        self._incompatible_dependencies = []
        
        dependencies = self.get_all_dependencies(include_optional)
        results = {
            'satisfied': [],
            'missing': [],
            'incompatible': [],
            'optional_missing': []
        }
        
        for dep in dependencies:
            satisfied, info = self.check_dependency(dep)
            
            if satisfied:
                results['satisfied'].append({
                    'name': dep.name,
                    'version': info,
                    'description': dep.description
                })
            else:
                dep_info = {
                    'name': dep.name,
                    'reason': info,
                    'description': dep.description,
                    'platform': dep.platform,
                    'required_version': dep.min_version
                }
                
                if dep.optional:
                    results['optional_missing'].append(dep_info)
                elif "Not installed" in info:
                    results['missing'].append(dep_info)
                    self._missing_dependencies.append(dep)
                else:
                    results['incompatible'].append(dep_info)
                    self._incompatible_dependencies.append((dep, info))
        
        # Add summary
        results['summary'] = {
            'total': len(dependencies),
            'satisfied': len(results['satisfied']),
            'missing': len(results['missing']),
            'incompatible': len(results['incompatible']),
            'optional_missing': len(results['optional_missing']),
            'all_required_satisfied': len(results['missing']) == 0 and len(results['incompatible']) == 0
        }
        
        return results
    
    def generate_requirements_file(self, output_path: Path, 
                                 platform_specific: bool = True) -> None:
        """Generate a requirements.txt file for the current platform."""
        dependencies = self.get_all_dependencies(include_optional=False)
        
        lines = []
        lines.append("# Auriel AI Requirements")
        lines.append(f"# Generated for: {self.detector.get_platform_string()}")
        lines.append("")
        
        # Core dependencies
        lines.append("# Core Dependencies")
        for dep in self.CORE_DEPENDENCIES:
            line = dep.name
            if dep.min_version:
                line += f">={dep.min_version}"
            if dep.description:
                line += f"  # {dep.description}"
            lines.append(line)
        
        # Platform-specific dependencies
        if platform_specific:
            platform = self.get_platform_name()
            platform_deps = [d for d in self.PLATFORM_DEPENDENCIES 
                           if d.matches_platform(platform) and not d.optional]
            
            if platform_deps:
                lines.append("")
                lines.append(f"# {platform.title()}-specific Dependencies")
                for dep in platform_deps:
                    line = dep.name
                    if dep.min_version:
                        line += f">={dep.min_version}"
                    if dep.description:
                        line += f"  # {dep.description}"
                    lines.append(line)
        
        output_path.write_text('\n'.join(lines))
    
    def install_missing_dependencies(self, upgrade: bool = False) -> Dict[str, bool]:
        """Install missing dependencies."""
        results = {}
        
        for dep in self._missing_dependencies:
            success = self.install_dependency(dep, upgrade)
            results[dep.name] = success
        
        # Clear cache after installation
        self._installed_cache.clear()
        
        return results
    
    def install_dependency(self, dep: Dependency, upgrade: bool = False) -> bool:
        """Install a single dependency."""
        cmd = [sys.executable, "-m", "pip", "install"]
        
        if upgrade:
            cmd.append("--upgrade")
        
        # Build package specification
        package_spec = dep.name
        if dep.min_version:
            package_spec += f">={dep.min_version}"
        if dep.max_version:
            package_spec += f",<={dep.max_version}"
        
        cmd.append(package_spec)
        
        try:
            logger.info(f"Installing {package_spec}...")
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install {dep.name}: {e.stderr}")
            return False
    
    def check_system_dependencies(self) -> Dict[str, Dict[str, Any]]:
        """Check for system-level dependencies like FFmpeg."""
        system_deps = {}
        
        # Check FFmpeg
        ffmpeg_info = self._check_command("ffmpeg", ["-version"])
        system_deps["ffmpeg"] = {
            "installed": ffmpeg_info[0],
            "version": ffmpeg_info[1],
            "required": True,
            "description": "Video/audio processing"
        }
        
        # Check Redis (optional)
        redis_info = self._check_command("redis-cli", ["--version"])
        system_deps["redis"] = {
            "installed": redis_info[0],
            "version": redis_info[1],
            "required": False,
            "description": "Message queue and caching"
        }
        
        # Platform-specific checks
        if self.detector.is_macos:
            # Check Homebrew
            brew_info = self._check_command("brew", ["--version"])
            system_deps["homebrew"] = {
                "installed": brew_info[0],
                "version": brew_info[1],
                "required": False,
                "description": "Package manager for macOS"
            }
        
        return system_deps
    
    def _check_command(self, command: str, args: List[str]) -> Tuple[bool, Optional[str]]:
        """Check if a command exists and get its version."""
        try:
            result = subprocess.run([command] + args, 
                                  capture_output=True, text=True, check=True)
            # Try to extract version from output
            output = result.stdout.strip()
            lines = output.split('\n')
            version_line = lines[0] if lines else ""
            return True, version_line
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False, None
    
    def export_dependency_report(self, output_path: Path) -> None:
        """Export a comprehensive dependency report."""
        report = {
            "platform": self.detector.get_platform_string(),
            "python_version": '.'.join(map(str, self.detector.get_python_version())),
            "timestamp": str(Path.cwd()),
            "dependencies": self.verify_all_dependencies(include_optional=True),
            "system_dependencies": self.check_system_dependencies()
        }
        
        output_path.write_text(json.dumps(report, indent=2))
    
    def get_install_commands(self) -> List[str]:
        """Get platform-specific install commands for missing dependencies."""
        commands = []
        
        # Python dependencies
        if self._missing_dependencies:
            pip_packages = []
            for dep in self._missing_dependencies:
                if dep.install_command:
                    commands.append(dep.install_command)
                else:
                    package_spec = dep.name
                    if dep.min_version:
                        package_spec += f">={dep.min_version}"
                    pip_packages.append(package_spec)
            
            if pip_packages:
                commands.append(f"pip install {' '.join(pip_packages)}")
        
        # System dependencies
        system_deps = self.check_system_dependencies()
        
        if self.detector.is_macos:
            if not system_deps.get("ffmpeg", {}).get("installed"):
                commands.append("brew install ffmpeg")
            if not system_deps.get("redis", {}).get("installed"):
                commands.append("brew install redis")
        elif self.detector.is_windows:
            if not system_deps.get("ffmpeg", {}).get("installed"):
                commands.append("# Download FFmpeg from https://ffmpeg.org/download.html")
        else:  # Linux
            if not system_deps.get("ffmpeg", {}).get("installed"):
                commands.append("sudo apt-get install ffmpeg  # For Debian/Ubuntu")
                commands.append("# or: sudo yum install ffmpeg  # For RedHat/CentOS")
        
        return commands