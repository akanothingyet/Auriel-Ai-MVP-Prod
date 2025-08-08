"""
Platform-specific configuration management for Auriel AI.
Handles loading and managing OS-specific settings.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional
from .detector import PlatformDetector, Platform


class PlatformConfig:
    """Manages platform-specific configuration settings."""
    
    DEFAULT_CONFIGS = {
        Platform.MACOS: {
            "gpu": {
                "backend": "metal",
                "prefer_gpu": True,
                "fallback_to_cpu": True
            },
            "paths": {
                "config_dir": "~/Library/Application Support/AurielAI",
                "cache_dir": "~/Library/Caches/AurielAI",
                "log_dir": "~/Library/Logs/AurielAI",
                "temp_dir": "/var/tmp/auriel-ai"
            },
            "credentials": {
                "backend": "keychain",
                "service_name": "com.auriel-ai.credentials"
            },
            "process": {
                "shell": "/bin/zsh",
                "max_processes": 8,
                "nice_level": 10
            },
            "ffmpeg": {
                "path": "/opt/homebrew/bin/ffmpeg",
                "fallback_paths": ["/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]
            }
        },
        Platform.WINDOWS: {
            "gpu": {
                "backend": "cuda",
                "prefer_gpu": True,
                "fallback_to_cpu": True,
                "cuda_device": 0
            },
            "paths": {
                "config_dir": "%APPDATA%\\AurielAI",
                "cache_dir": "%LOCALAPPDATA%\\AurielAI\\Cache",
                "log_dir": "%LOCALAPPDATA%\\AurielAI\\Logs",
                "temp_dir": "%TEMP%\\auriel-ai"
            },
            "credentials": {
                "backend": "credential_manager",
                "target_name": "AurielAI"
            },
            "process": {
                "shell": "cmd.exe",
                "max_processes": 8,
                "priority_class": "NORMAL_PRIORITY_CLASS"
            },
            "ffmpeg": {
                "path": "C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe",
                "fallback_paths": ["C:\\ffmpeg\\bin\\ffmpeg.exe", "ffmpeg.exe"]
            }
        },
        Platform.LINUX: {
            "gpu": {
                "backend": "cuda",
                "prefer_gpu": True,
                "fallback_to_cpu": True,
                "cuda_device": 0
            },
            "paths": {
                "config_dir": "~/.config/auriel-ai",
                "cache_dir": "~/.cache/auriel-ai",
                "log_dir": "~/.local/share/auriel-ai/logs",
                "temp_dir": "/tmp/auriel-ai"
            },
            "credentials": {
                "backend": "file",
                "storage_path": "~/.config/auriel-ai/credentials.enc"
            },
            "process": {
                "shell": "/bin/bash",
                "max_processes": 8,
                "nice_level": 10
            },
            "ffmpeg": {
                "path": "/usr/bin/ffmpeg",
                "fallback_paths": ["/usr/local/bin/ffmpeg", "ffmpeg"]
            }
        }
    }
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize platform configuration."""
        self.detector = PlatformDetector()
        self.config_path = config_path
        self._config = {}
        self._user_config = {}
        self._load_config()
    
    def _load_config(self) -> None:
        """Load platform-specific configuration."""
        # Load default config for current platform
        platform = self.detector.current_platform
        self._config = self.DEFAULT_CONFIGS.get(
            platform, 
            self.DEFAULT_CONFIGS[Platform.LINUX]  # Linux as fallback
        ).copy()
        
        # Load user config if exists
        if self.config_path and self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    self._user_config = json.load(f)
                # Merge user config with defaults
                self._merge_configs(self._config, self._user_config)
            except Exception as e:
                print(f"Warning: Failed to load user config: {e}")
    
    def _merge_configs(self, base: Dict, override: Dict) -> None:
        """Recursively merge override config into base config."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_configs(base[key], value)
            else:
                base[key] = value
    
    def _expand_path(self, path: str) -> Path:
        """Expand environment variables and user paths."""
        # Expand environment variables
        path = os.path.expandvars(path)
        # Expand user home directory
        path = os.path.expanduser(path)
        return Path(path)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key."""
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_path(self, key: str) -> Path:
        """Get a path configuration value with expansion."""
        path_str = self.get(key)
        if path_str:
            return self._expand_path(path_str)
        raise ValueError(f"Path configuration '{key}' not found")
    
    def get_gpu_backend(self) -> str:
        """Get the GPU backend for current platform."""
        return self.get("gpu.backend", "cpu")
    
    def get_credential_backend(self) -> str:
        """Get the credential storage backend."""
        return self.get("credentials.backend", "file")
    
    def get_ffmpeg_path(self) -> Optional[Path]:
        """Get the FFmpeg executable path."""
        # Try primary path
        primary = self.get("ffmpeg.path")
        if primary:
            path = self._expand_path(primary)
            if path.exists():
                return path
        
        # Try fallback paths
        fallbacks = self.get("ffmpeg.fallback_paths", [])
        for fallback in fallbacks:
            path = self._expand_path(fallback)
            if path.exists():
                return path
        
        return None
    
    def ensure_directories(self) -> None:
        """Ensure all configured directories exist."""
        dir_keys = ["paths.config_dir", "paths.cache_dir", "paths.log_dir", "paths.temp_dir"]
        for key in dir_keys:
            try:
                path = self.get_path(key)
                path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                print(f"Warning: Failed to create directory for {key}: {e}")
    
    def save_user_config(self, config: Dict) -> None:
        """Save user configuration override."""
        if self.config_path:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)
            self._user_config = config
            self._load_config()  # Reload to apply changes
    
    def get_all_configs(self) -> Dict:
        """Get all current configuration values."""
        return self._config.copy()