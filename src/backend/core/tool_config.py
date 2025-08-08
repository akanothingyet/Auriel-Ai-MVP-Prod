"""
Automatic tool detection and configuration.
Discovers installed tools and configures optimal settings.
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
import logging

from .platform import PlatformDetector
from .filesystem import PathManager, SafePath
from .binary_manager import BinaryManager, BinaryTool


logger = logging.getLogger(__name__)


@dataclass
class ToolConfig:
    """Configuration for a detected tool."""
    name: str
    executable: Path
    version: str
    features: Dict[str, bool]
    settings: Dict[str, Any]
    environment: Dict[str, str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['executable'] = str(self.executable)
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ToolConfig':
        """Create from dictionary."""
        data['executable'] = Path(data['executable'])
        return cls(**data)


class ToolAutoConfigurator:
    """Automatically detects and configures tools."""
    
    def __init__(self):
        """Initialize auto-configurator."""
        self.detector = PlatformDetector()
        self.path_manager = PathManager()
        self.binary_manager = BinaryManager()
        self.configs: Dict[str, ToolConfig] = {}
        
        # Configuration file location
        self.config_dir = self.path_manager.get_app_config_dir() / "tools"
        self.config_file = self.config_dir / "tool_configs.json"
    
    def detect_all_tools(self) -> Dict[str, ToolConfig]:
        """Detect and configure all available tools."""
        self.configs.clear()
        
        # Check predefined tools
        tool_report = self.binary_manager.check_all_tools()
        
        for tool_name, info in tool_report['tools'].items():
            if info['installed']:
                config = self._configure_tool(tool_name, Path(info['path']), info.get('version'))
                if config:
                    self.configs[tool_name] = config
        
        # Detect additional tools
        self._detect_gpu_tools()
        self._detect_ml_frameworks()
        self._detect_dev_tools()
        self._detect_media_tools()
        
        # Save configurations
        self.save_configs()
        
        return self.configs
    
    def _configure_tool(self, name: str, path: Path, version: Optional[str] = None) -> Optional[ToolConfig]:
        """Configure a specific tool."""
        if name == "ffmpeg":
            return self._configure_ffmpeg(path, version)
        elif name == "git":
            return self._configure_git(path, version)
        elif name == "docker":
            return self._configure_docker(path, version)
        elif name == "redis":
            return self._configure_redis(path, version)
        else:
            # Generic configuration
            return ToolConfig(
                name=name,
                executable=path,
                version=version or "unknown",
                features={},
                settings={},
                environment={}
            )
    
    def _configure_ffmpeg(self, path: Path, version: Optional[str]) -> ToolConfig:
        """Configure FFmpeg with detected capabilities."""
        features = {}
        settings = {}
        
        try:
            # Check for codecs
            result = subprocess.run(
                [str(path), "-codecs"],
                capture_output=True,
                text=True,
                check=True
            )
            
            codecs_output = result.stdout
            
            # Check for common codecs
            features['h264'] = 'h264' in codecs_output
            features['h265'] = 'h265' in codecs_output or 'hevc' in codecs_output
            features['vp9'] = 'vp9' in codecs_output
            features['av1'] = 'av1' in codecs_output
            features['opus'] = 'opus' in codecs_output
            features['aac'] = 'aac' in codecs_output
            
            # Check for hardware acceleration
            result = subprocess.run(
                [str(path), "-hwaccels"],
                capture_output=True,
                text=True,
                check=True
            )
            
            hwaccel_output = result.stdout
            
            if self.detector.is_macos:
                features['videotoolbox'] = 'videotoolbox' in hwaccel_output
            elif self.detector.is_windows:
                features['dxva2'] = 'dxva2' in hwaccel_output
                features['d3d11va'] = 'd3d11va' in hwaccel_output
                features['qsv'] = 'qsv' in hwaccel_output
            else:
                features['vaapi'] = 'vaapi' in hwaccel_output
                features['vdpau'] = 'vdpau' in hwaccel_output
            
            features['cuda'] = 'cuda' in hwaccel_output
            features['nvenc'] = self._check_nvenc_support(path)
            
            # Optimal settings based on features
            if features.get('nvenc'):
                settings['encoder'] = 'h264_nvenc'
                settings['decoder'] = 'h264_cuvid'
            elif features.get('videotoolbox'):
                settings['encoder'] = 'h264_videotoolbox'
                settings['decoder'] = 'h264_videotoolbox'
            elif features.get('qsv'):
                settings['encoder'] = 'h264_qsv'
                settings['decoder'] = 'h264_qsv'
            else:
                settings['encoder'] = 'libx264'
                settings['decoder'] = 'h264'
            
            # Default quality settings
            settings['preset'] = 'medium'
            settings['crf'] = 23
            settings['audio_codec'] = 'aac' if features.get('aac') else 'mp3'
            
        except Exception as e:
            logger.warning(f"Error configuring FFmpeg: {e}")
            features = {}
            settings = {'encoder': 'libx264', 'decoder': 'h264'}
        
        return ToolConfig(
            name="ffmpeg",
            executable=path,
            version=version or "unknown",
            features=features,
            settings=settings,
            environment={}
        )
    
    def _check_nvenc_support(self, ffmpeg_path: Path) -> bool:
        """Check if NVENC is available."""
        try:
            result = subprocess.run(
                [str(ffmpeg_path), "-encoders"],
                capture_output=True,
                text=True,
                check=True
            )
            return 'h264_nvenc' in result.stdout
        except:
            return False
    
    def _configure_git(self, path: Path, version: Optional[str]) -> ToolConfig:
        """Configure Git with user settings."""
        features = {}
        settings = {}
        
        try:
            # Check for LFS support
            result = subprocess.run(
                ["git", "lfs", "version"],
                capture_output=True,
                text=True
            )
            features['lfs'] = result.returncode == 0
            
            # Get user config
            user_name = subprocess.run(
                ["git", "config", "--global", "user.name"],
                capture_output=True,
                text=True
            ).stdout.strip()
            
            user_email = subprocess.run(
                ["git", "config", "--global", "user.email"],
                capture_output=True,
                text=True
            ).stdout.strip()
            
            if user_name:
                settings['user_name'] = user_name
            if user_email:
                settings['user_email'] = user_email
            
            # Check for GPG signing
            gpg_sign = subprocess.run(
                ["git", "config", "--global", "commit.gpgsign"],
                capture_output=True,
                text=True
            ).stdout.strip()
            
            features['gpg_signing'] = gpg_sign.lower() == 'true'
            
        except Exception as e:
            logger.warning(f"Error configuring Git: {e}")
        
        return ToolConfig(
            name="git",
            executable=path,
            version=version or "unknown",
            features=features,
            settings=settings,
            environment={}
        )
    
    def _configure_docker(self, path: Path, version: Optional[str]) -> ToolConfig:
        """Configure Docker with runtime info."""
        features = {}
        settings = {}
        environment = {}
        
        try:
            # Check if Docker daemon is running
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True,
                text=True
            )
            
            features['daemon_running'] = result.returncode == 0
            
            if features['daemon_running']:
                info_output = result.stdout
                
                # Parse some useful info
                features['swarm'] = 'Swarm: active' in info_output
                features['buildkit'] = 'buildkit' in info_output.lower()
                
                # Check for Docker Compose
                compose_result = subprocess.run(
                    ["docker", "compose", "version"],
                    capture_output=True,
                    text=True
                )
                features['compose_v2'] = compose_result.returncode == 0
                
                if not features['compose_v2']:
                    # Try old docker-compose
                    compose_result = subprocess.run(
                        ["docker-compose", "--version"],
                        capture_output=True,
                        text=True
                    )
                    features['compose_v1'] = compose_result.returncode == 0
            
            # Enable BuildKit by default
            if features.get('buildkit'):
                environment['DOCKER_BUILDKIT'] = '1'
            
        except Exception as e:
            logger.warning(f"Error configuring Docker: {e}")
        
        return ToolConfig(
            name="docker",
            executable=path,
            version=version or "unknown",
            features=features,
            settings=settings,
            environment=environment
        )
    
    def _configure_redis(self, path: Path, version: Optional[str]) -> ToolConfig:
        """Configure Redis client."""
        features = {}
        settings = {}
        
        try:
            # Check if Redis server is running
            result = subprocess.run(
                ["redis-cli", "ping"],
                capture_output=True,
                text=True
            )
            
            features['server_running'] = result.returncode == 0 and result.stdout.strip() == 'PONG'
            
            if features['server_running']:
                # Get server info
                info_result = subprocess.run(
                    ["redis-cli", "INFO", "server"],
                    capture_output=True,
                    text=True
                )
                
                if info_result.returncode == 0:
                    for line in info_result.stdout.split('\n'):
                        if line.startswith('redis_version:'):
                            settings['server_version'] = line.split(':')[1].strip()
                        elif line.startswith('tcp_port:'):
                            settings['port'] = line.split(':')[1].strip()
            
        except Exception as e:
            logger.warning(f"Error configuring Redis: {e}")
        
        return ToolConfig(
            name="redis",
            executable=path,
            version=version or "unknown",
            features=features,
            settings=settings,
            environment={}
        )
    
    def _detect_gpu_tools(self):
        """Detect GPU-related tools."""
        # NVIDIA tools
        if self.detector.has_nvidia_gpu():
            nvidia_smi = self.binary_manager.find_tool("nvidia-smi")
            if nvidia_smi:
                try:
                    result = subprocess.run(
                        [str(nvidia_smi), "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    
                    info = result.stdout.strip().split(',')
                    if len(info) >= 3:
                        config = ToolConfig(
                            name="nvidia-smi",
                            executable=nvidia_smi,
                            version=info[1].strip(),
                            features={
                                'cuda_available': True,
                                'gpu_name': info[0].strip(),
                                'memory_mb': int(info[2].strip().split()[0])
                            },
                            settings={},
                            environment={}
                        )
                        self.configs['nvidia-smi'] = config
                except:
                    pass
        
        # AMD tools
        if self.detector.has_amd_gpu():
            rocm_smi = self.binary_manager.find_tool("rocm-smi")
            if rocm_smi:
                self.configs['rocm-smi'] = ToolConfig(
                    name="rocm-smi",
                    executable=rocm_smi,
                    version="detected",
                    features={'rocm_available': True},
                    settings={},
                    environment={}
                )
    
    def _detect_ml_frameworks(self):
        """Detect machine learning frameworks."""
        # This would typically check Python packages, but we'll check for CLI tools
        
        # TensorFlow
        tf_tools = ['tensorboard', 'saved_model_cli']
        for tool in tf_tools:
            path = self.binary_manager.find_tool(tool)
            if path:
                self.configs[tool] = ToolConfig(
                    name=tool,
                    executable=path,
                    version="detected",
                    features={'tensorflow': True},
                    settings={},
                    environment={}
                )
        
        # PyTorch
        torch_serve = self.binary_manager.find_tool("torchserve")
        if torch_serve:
            self.configs['torchserve'] = ToolConfig(
                name="torchserve",
                executable=torch_serve,
                version="detected",
                features={'pytorch': True},
                settings={},
                environment={}
            )
    
    def _detect_dev_tools(self):
        """Detect development tools."""
        dev_tools = [
            'node', 'npm', 'yarn', 'pnpm',  # JavaScript
            'cargo', 'rustc',  # Rust
            'go',  # Go
            'java', 'javac', 'mvn', 'gradle',  # Java
            'dotnet',  # .NET
            'make', 'cmake',  # Build tools
            'gcc', 'g++', 'clang',  # C/C++ compilers
        ]
        
        for tool in dev_tools:
            path = self.binary_manager.find_tool(tool)
            if path:
                version = self._get_tool_version(tool, path)
                self.configs[tool] = ToolConfig(
                    name=tool,
                    executable=path,
                    version=version or "detected",
                    features={},
                    settings={},
                    environment={}
                )
    
    def _detect_media_tools(self):
        """Detect media processing tools."""
        media_tools = [
            'imagemagick', 'convert',  # Image processing
            'sox',  # Audio processing
            'mediainfo',  # Media analysis
            'exiftool',  # Metadata
        ]
        
        for tool in media_tools:
            path = self.binary_manager.find_tool(tool)
            if path:
                version = self._get_tool_version(tool, path)
                self.configs[tool] = ToolConfig(
                    name=tool,
                    executable=path,
                    version=version or "detected",
                    features={},
                    settings={},
                    environment={}
                )
    
    def _get_tool_version(self, tool_name: str, path: Path) -> Optional[str]:
        """Get version for a generic tool."""
        version_flags = ['--version', '-version', 'version', '-v', '-V']
        
        for flag in version_flags:
            try:
                result = subprocess.run(
                    [str(path), flag],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                
                if result.returncode == 0 and result.stdout:
                    # Return first line
                    return result.stdout.strip().split('\n')[0]
            except:
                continue
        
        return None
    
    def save_configs(self) -> None:
        """Save tool configurations to disk."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        data = {
            name: config.to_dict()
            for name, config in self.configs.items()
        }
        
        self.config_file.write_text(json.dumps(data, indent=2))
    
    def load_configs(self) -> Dict[str, ToolConfig]:
        """Load tool configurations from disk."""
        if not self.config_file.exists():
            return {}
        
        try:
            data = json.loads(self.config_file.read_text())
            self.configs = {
                name: ToolConfig.from_dict(config_data)
                for name, config_data in data.items()
            }
            return self.configs
        except Exception as e:
            logger.error(f"Error loading tool configs: {e}")
            return {}
    
    def get_optimal_settings(self, tool_name: str, task: str = "default") -> Dict[str, Any]:
        """Get optimal settings for a specific task."""
        if tool_name not in self.configs:
            return {}
        
        config = self.configs[tool_name]
        settings = config.settings.copy()
        
        # Task-specific optimizations
        if tool_name == "ffmpeg":
            if task == "streaming":
                settings['preset'] = 'ultrafast'
                settings['tune'] = 'zerolatency'
                settings['buffer_size'] = '1M'
            elif task == "quality":
                settings['preset'] = 'slow'
                settings['crf'] = 18
            elif task == "size":
                settings['preset'] = 'slow'
                settings['crf'] = 28
        
        return settings
    
    def get_environment(self, tools: List[str]) -> Dict[str, str]:
        """Get combined environment variables for multiple tools."""
        env = {}
        
        for tool_name in tools:
            if tool_name in self.configs:
                env.update(self.configs[tool_name].environment)
        
        return env
    
    def verify_requirements(self, required_tools: List[str]) -> Tuple[bool, List[str]]:
        """Verify that required tools are available."""
        missing = []
        
        for tool in required_tools:
            if tool not in self.configs:
                # Try to detect it
                path = self.binary_manager.find_tool(tool)
                if not path:
                    missing.append(tool)
        
        return len(missing) == 0, missing
    
    def export_report(self, output_path: Path) -> None:
        """Export a comprehensive tool report."""
        report = {
            "platform": self.detector.get_platform_string(),
            "detected_tools": len(self.configs),
            "tools": {}
        }
        
        for name, config in self.configs.items():
            report["tools"][name] = {
                "executable": str(config.executable),
                "version": config.version,
                "features": config.features,
                "settings": config.settings
            }
        
        output_path.write_text(json.dumps(report, indent=2))


# Convenience function
def auto_configure_tools() -> Dict[str, ToolConfig]:
    """Automatically detect and configure all available tools."""
    configurator = ToolAutoConfigurator()
    return configurator.detect_all_tools()