"""
Cross-platform binary tool management.
Handles detection, installation guidance, and version checking for external tools.
"""

import subprocess
import shutil
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from abc import ABC, abstractmethod
import logging

from .platform import PlatformDetector
from .filesystem import PathManager, SafePath


logger = logging.getLogger(__name__)


@dataclass
class BinaryTool:
    """Represents an external binary tool."""
    name: str
    executable: str
    required: bool = True
    min_version: Optional[str] = None
    version_pattern: Optional[str] = None
    version_command: List[str] = None
    install_urls: Dict[str, str] = None
    install_commands: Dict[str, str] = None
    description: str = ""
    
    def __post_init__(self):
        if self.version_command is None:
            self.version_command = ["--version"]
        if self.install_urls is None:
            self.install_urls = {}
        if self.install_commands is None:
            self.install_commands = {}


class BinaryToolInterface(ABC):
    """Abstract interface for platform-specific binary management."""
    
    @abstractmethod
    def find_executable(self, name: str) -> Optional[Path]:
        """Find an executable in the system PATH."""
        pass
    
    @abstractmethod
    def get_system_paths(self) -> List[Path]:
        """Get platform-specific system paths where binaries might be located."""
        pass
    
    @abstractmethod
    def install_tool(self, tool: BinaryTool) -> bool:
        """Attempt to install a tool using platform-specific package manager."""
        pass


class WindowsBinaryManager(BinaryToolInterface):
    """Windows-specific binary management."""
    
    def __init__(self):
        self.detector = PlatformDetector()
    
    def find_executable(self, name: str) -> Optional[Path]:
        """Find executable using 'where' command."""
        # Add .exe if not present
        if not name.endswith('.exe'):
            name = f"{name}.exe"
        
        result = shutil.which(name)
        if result:
            return Path(result)
        
        # Try using 'where' command
        try:
            result = subprocess.run(
                ["where", name],
                capture_output=True,
                text=True,
                check=True
            )
            paths = result.stdout.strip().split('\n')
            if paths and paths[0]:
                return Path(paths[0])
        except:
            pass
        
        return None
    
    def get_system_paths(self) -> List[Path]:
        """Get common Windows binary locations."""
        paths = []
        
        # Common paths
        common_paths = [
            Path("C:/Program Files"),
            Path("C:/Program Files (x86)"),
            Path(os.environ.get("LOCALAPPDATA", "C:/Users/Default/AppData/Local")),
            Path("C:/ProgramData"),
            Path("C:/tools"),  # Chocolatey default
        ]
        
        # Add paths from environment
        if "PATH" in os.environ:
            for path_str in os.environ["PATH"].split(";"):
                if path_str:
                    paths.append(Path(path_str))
        
        paths.extend(common_paths)
        
        # FFmpeg common locations
        paths.extend([
            Path("C:/ffmpeg/bin"),
            Path("C:/Program Files/ffmpeg/bin"),
            Path("C:/tools/ffmpeg/bin"),
        ])
        
        return [p for p in paths if p.exists()]
    
    def install_tool(self, tool: BinaryTool) -> bool:
        """Try to install tool using chocolatey or scoop."""
        # Check if chocolatey is available
        if shutil.which("choco"):
            try:
                subprocess.run(
                    ["choco", "install", tool.name, "-y"],
                    check=True,
                    capture_output=True
                )
                return True
            except:
                pass
        
        # Check if scoop is available
        if shutil.which("scoop"):
            try:
                subprocess.run(
                    ["scoop", "install", tool.name],
                    check=True,
                    capture_output=True
                )
                return True
            except:
                pass
        
        return False


class MacOSBinaryManager(BinaryToolInterface):
    """macOS-specific binary management."""
    
    def find_executable(self, name: str) -> Optional[Path]:
        """Find executable using standard methods."""
        result = shutil.which(name)
        if result:
            return Path(result)
        
        # Try common macOS locations
        common_paths = [
            f"/usr/local/bin/{name}",
            f"/opt/homebrew/bin/{name}",  # Apple Silicon
            f"/usr/bin/{name}",
            f"/opt/local/bin/{name}",  # MacPorts
            f"/Applications/{name}.app/Contents/MacOS/{name}",
        ]
        
        for path_str in common_paths:
            path = Path(path_str)
            if path.exists() and path.is_file():
                return path
        
        return None
    
    def get_system_paths(self) -> List[Path]:
        """Get common macOS binary locations."""
        paths = [
            Path("/usr/local/bin"),
            Path("/usr/bin"),
            Path("/opt/homebrew/bin"),  # Apple Silicon
            Path("/opt/local/bin"),  # MacPorts
            Path("/Applications"),
            Path.home() / "Applications",
        ]
        
        # Add paths from environment
        if "PATH" in os.environ:
            for path_str in os.environ["PATH"].split(":"):
                if path_str:
                    paths.append(Path(path_str))
        
        return [p for p in paths if p.exists()]
    
    def install_tool(self, tool: BinaryTool) -> bool:
        """Try to install tool using homebrew."""
        if shutil.which("brew"):
            try:
                subprocess.run(
                    ["brew", "install", tool.name],
                    check=True,
                    capture_output=True
                )
                return True
            except:
                pass
        
        return False


class LinuxBinaryManager(BinaryToolInterface):
    """Linux-specific binary management."""
    
    def __init__(self):
        self.detector = PlatformDetector()
        self._detect_distro()
    
    def _detect_distro(self):
        """Detect Linux distribution."""
        self.distro = "unknown"
        self.package_manager = None
        
        # Check for common package managers
        if shutil.which("apt-get"):
            self.distro = "debian"
            self.package_manager = "apt-get"
        elif shutil.which("yum"):
            self.distro = "redhat"
            self.package_manager = "yum"
        elif shutil.which("dnf"):
            self.distro = "fedora"
            self.package_manager = "dnf"
        elif shutil.which("pacman"):
            self.distro = "arch"
            self.package_manager = "pacman"
        elif shutil.which("zypper"):
            self.distro = "suse"
            self.package_manager = "zypper"
    
    def find_executable(self, name: str) -> Optional[Path]:
        """Find executable using standard methods."""
        result = shutil.which(name)
        if result:
            return Path(result)
        
        # Try common Linux locations
        common_paths = [
            f"/usr/local/bin/{name}",
            f"/usr/bin/{name}",
            f"/bin/{name}",
            f"/opt/{name}/bin/{name}",
            f"/snap/bin/{name}",  # Snap packages
        ]
        
        for path_str in common_paths:
            path = Path(path_str)
            if path.exists() and path.is_file():
                return path
        
        return None
    
    def get_system_paths(self) -> List[Path]:
        """Get common Linux binary locations."""
        paths = [
            Path("/usr/local/bin"),
            Path("/usr/bin"),
            Path("/bin"),
            Path("/opt"),
            Path("/snap/bin"),
            Path.home() / ".local" / "bin",
        ]
        
        # Add paths from environment
        if "PATH" in os.environ:
            for path_str in os.environ["PATH"].split(":"):
                if path_str:
                    paths.append(Path(path_str))
        
        return [p for p in paths if p.exists()]
    
    def install_tool(self, tool: BinaryTool) -> bool:
        """Try to install tool using the detected package manager."""
        if not self.package_manager:
            return False
        
        try:
            if self.package_manager == "apt-get":
                subprocess.run(
                    ["sudo", "apt-get", "install", "-y", tool.name],
                    check=True,
                    capture_output=True
                )
            elif self.package_manager == "yum":
                subprocess.run(
                    ["sudo", "yum", "install", "-y", tool.name],
                    check=True,
                    capture_output=True
                )
            elif self.package_manager == "dnf":
                subprocess.run(
                    ["sudo", "dnf", "install", "-y", tool.name],
                    check=True,
                    capture_output=True
                )
            elif self.package_manager == "pacman":
                subprocess.run(
                    ["sudo", "pacman", "-S", "--noconfirm", tool.name],
                    check=True,
                    capture_output=True
                )
            elif self.package_manager == "zypper":
                subprocess.run(
                    ["sudo", "zypper", "install", "-y", tool.name],
                    check=True,
                    capture_output=True
                )
            else:
                return False
            
            return True
        except:
            return False


class BinaryManager:
    """Unified binary tool management across platforms."""
    
    # Define common tools
    TOOLS = [
        BinaryTool(
            name="ffmpeg",
            executable="ffmpeg",
            required=True,
            min_version="4.0",
            version_pattern=r"ffmpeg version (\d+\.\d+)",
            description="Audio/video processing",
            install_urls={
                "windows": "https://ffmpeg.org/download.html#build-windows",
                "macos": "https://ffmpeg.org/download.html#build-mac",
                "linux": "https://ffmpeg.org/download.html#build-linux"
            },
            install_commands={
                "windows": "choco install ffmpeg",
                "macos": "brew install ffmpeg",
                "linux": "sudo apt-get install ffmpeg"
            }
        ),
        BinaryTool(
            name="redis",
            executable="redis-cli",
            required=False,
            min_version="5.0",
            version_pattern=r"redis-cli (\d+\.\d+)",
            description="In-memory data store",
            install_commands={
                "windows": "choco install redis-64",
                "macos": "brew install redis",
                "linux": "sudo apt-get install redis-server"
            }
        ),
        BinaryTool(
            name="git",
            executable="git",
            required=False,
            min_version="2.0",
            version_pattern=r"git version (\d+\.\d+)",
            description="Version control",
            install_commands={
                "windows": "choco install git",
                "macos": "brew install git",
                "linux": "sudo apt-get install git"
            }
        ),
        BinaryTool(
            name="docker",
            executable="docker",
            required=False,
            min_version="20.0",
            version_pattern=r"Docker version (\d+\.\d+)",
            description="Container runtime",
            install_urls={
                "windows": "https://docs.docker.com/desktop/windows/install/",
                "macos": "https://docs.docker.com/desktop/mac/install/",
                "linux": "https://docs.docker.com/engine/install/"
            }
        ),
    ]
    
    def __init__(self):
        """Initialize binary manager with platform-specific backend."""
        self.detector = PlatformDetector()
        self.path_manager = PathManager()
        self._tool_cache: Dict[str, Dict[str, Any]] = {}
        
        # Select platform-specific implementation
        if self.detector.is_windows:
            self.backend = WindowsBinaryManager()
        elif self.detector.is_macos:
            self.backend = MacOSBinaryManager()
        else:
            self.backend = LinuxBinaryManager()
    
    def find_tool(self, tool_name: str) -> Optional[Path]:
        """Find a tool by name."""
        # Check cache first
        if tool_name in self._tool_cache:
            cached_path = self._tool_cache[tool_name].get("path")
            if cached_path and Path(cached_path).exists():
                return Path(cached_path)
        
        # Find the tool definition
        tool = None
        for t in self.TOOLS:
            if t.name == tool_name or t.executable == tool_name:
                tool = t
                break
        
        if not tool:
            # Try to find unknown tool
            path = self.backend.find_executable(tool_name)
            if path:
                self._tool_cache[tool_name] = {"path": str(path)}
            return path
        
        # Find the executable
        path = self.backend.find_executable(tool.executable)
        if path:
            self._tool_cache[tool_name] = {"path": str(path)}
        
        return path
    
    def get_tool_version(self, tool: BinaryTool, path: Path) -> Optional[str]:
        """Get the version of an installed tool."""
        try:
            cmd = [str(path)] + tool.version_command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            output = result.stdout + result.stderr
            
            if tool.version_pattern:
                match = re.search(tool.version_pattern, output)
                if match:
                    return match.group(1)
            
            # Fallback: return first line
            return output.strip().split('\n')[0]
        except:
            return None
    
    def check_tool(self, tool_name: str) -> Dict[str, Any]:
        """Check if a tool is installed and get its info."""
        # Find tool definition
        tool = None
        for t in self.TOOLS:
            if t.name == tool_name:
                tool = t
                break
        
        if not tool:
            return {
                "name": tool_name,
                "installed": False,
                "error": "Unknown tool"
            }
        
        # Find executable
        path = self.find_tool(tool_name)
        
        if not path:
            return {
                "name": tool.name,
                "installed": False,
                "required": tool.required,
                "description": tool.description,
                "install_commands": tool.install_commands,
                "install_urls": tool.install_urls
            }
        
        # Get version
        version = self.get_tool_version(tool, path)
        
        # Check version requirement
        version_ok = True
        if tool.min_version and version:
            try:
                # Simple version comparison (could be enhanced)
                installed_parts = version.split('.')[:2]
                required_parts = tool.min_version.split('.')[:2]
                
                installed_ver = float(f"{installed_parts[0]}.{installed_parts[1]}")
                required_ver = float(f"{required_parts[0]}.{required_parts[1]}")
                
                version_ok = installed_ver >= required_ver
            except:
                version_ok = True  # Assume OK if can't parse
        
        return {
            "name": tool.name,
            "installed": True,
            "path": str(path),
            "version": version,
            "version_ok": version_ok,
            "required": tool.required,
            "description": tool.description
        }
    
    def check_all_tools(self) -> Dict[str, Any]:
        """Check all defined tools."""
        results = {
            "tools": {},
            "missing_required": [],
            "missing_optional": [],
            "all_required_installed": True
        }
        
        for tool in self.TOOLS:
            info = self.check_tool(tool.name)
            results["tools"][tool.name] = info
            
            if not info["installed"]:
                if tool.required:
                    results["missing_required"].append(tool.name)
                    results["all_required_installed"] = False
                else:
                    results["missing_optional"].append(tool.name)
        
        return results
    
    def get_install_instructions(self, tool_name: str) -> Dict[str, Any]:
        """Get installation instructions for a tool."""
        # Find tool definition
        tool = None
        for t in self.TOOLS:
            if t.name == tool_name:
                tool = t
                break
        
        if not tool:
            return {"error": "Unknown tool"}
        
        platform = self.detector.get_platform_string().split()[0].lower()
        
        instructions = {
            "name": tool.name,
            "description": tool.description,
            "platform": platform
        }
        
        # Get platform-specific command
        if platform in tool.install_commands:
            instructions["command"] = tool.install_commands[platform]
        
        # Get platform-specific URL
        if platform in tool.install_urls:
            instructions["url"] = tool.install_urls[platform]
        
        # Add generic instructions
        if platform == "windows":
            if "command" not in instructions:
                instructions["alternatives"] = [
                    "Download from official website",
                    "Install using Chocolatey: choco install " + tool.name,
                    "Install using Scoop: scoop install " + tool.name
                ]
        elif platform == "macos":
            if "command" not in instructions:
                instructions["alternatives"] = [
                    "Download from official website",
                    "Install using Homebrew: brew install " + tool.name,
                    "Install using MacPorts: sudo port install " + tool.name
                ]
        else:  # Linux
            if "command" not in instructions:
                instructions["alternatives"] = [
                    "Download from official website",
                    "Install using package manager",
                    "Build from source"
                ]
        
        return instructions
    
    def add_to_path(self, directory: Path) -> bool:
        """Add a directory to the system PATH (requires restart)."""
        # This is informational only - actual PATH modification requires
        # system-specific approaches and usually admin privileges
        
        platform = self.detector.get_platform_string().split()[0].lower()
        
        logger.info(f"To add {directory} to PATH on {platform}:")
        
        if platform == "windows":
            logger.info("1. Open System Properties → Advanced → Environment Variables")
            logger.info("2. Edit the 'Path' variable")
            logger.info(f"3. Add: {directory}")
            logger.info("4. Restart your terminal")
        else:
            logger.info(f"Add to ~/.bashrc or ~/.zshrc:")
            logger.info(f'export PATH="$PATH:{directory}"')
            logger.info("Then run: source ~/.bashrc")
        
        return True
    
    def export_tool_report(self, output_path: Path) -> None:
        """Export a comprehensive tool report."""
        report = {
            "platform": self.detector.get_platform_string(),
            "timestamp": str(Path.cwd()),
            "tools": self.check_all_tools(),
            "system_paths": [str(p) for p in self.backend.get_system_paths()]
        }
        
        output_path.write_text(json.dumps(report, indent=2))


# Convenience function
def get_binary_manager() -> BinaryManager:
    """Get a configured binary manager instance."""
    return BinaryManager()