"""
Cross-platform path management using pathlib.
Handles platform-specific path operations and limitations.
"""

import os
import tempfile
from pathlib import Path, PurePath
from typing import List, Optional, Union
from ..platform.detector import PlatformDetector


class SafePath(type(Path())):
    """Platform-aware Path subclass with additional safety features."""
    
    def __new__(cls, *args, **kwargs):
        # Validate input path
        if args and args[0]:
            path_str = str(args[0])
            # Prevent path traversal
            if '../' in path_str or '..\\' in path_str:
                # Resolve to absolute path
                resolved = Path(path_str).resolve()
                args = (resolved,) + args[1:]
        
        if cls is SafePath:
            cls = WindowsSafePath if PlatformDetector().is_windows else PosixSafePath
        return super().__new__(cls, *args, **kwargs)
    
    def ensure_exists(self, parents: bool = True) -> 'SafePath':
        """Ensure the path exists, creating directories if needed."""
        if self.is_dir() or not self.suffix:
            self.mkdir(parents=parents, exist_ok=True)
        else:
            self.parent.mkdir(parents=parents, exist_ok=True)
        return self
    
    def is_safe_length(self) -> bool:
        """Check if the path length is within platform limits."""
        return True  # Override in platform-specific subclasses
    
    def shorten_if_needed(self) -> 'SafePath':
        """Shorten the path if it exceeds platform limits."""
        return self  # Override in platform-specific subclasses
    
    def relative_to_home(self) -> 'SafePath':
        """Get path relative to home directory if possible."""
        try:
            home = Path.home()
            return self.relative_to(home)
        except ValueError:
            return self


class WindowsSafePath(SafePath):
    """Windows-specific path with length checking."""
    
    MAX_PATH_LENGTH = 260
    
    def is_safe_length(self) -> bool:
        """Check if path is within Windows MAX_PATH limit."""
        return len(str(self)) < self.MAX_PATH_LENGTH
    
    def shorten_if_needed(self) -> 'WindowsSafePath':
        """Use short path names if path is too long."""
        if not self.is_safe_length() and self.exists():
            # Use Windows short path names (8.3 format)
            import ctypes
            from ctypes import wintypes
            
            # Get short path name
            GetShortPathNameW = ctypes.windll.kernel32.GetShortPathNameW
            GetShortPathNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
            GetShortPathNameW.restype = wintypes.DWORD
            
            long_path = str(self)
            buffer_size = GetShortPathNameW(long_path, None, 0)
            
            if buffer_size:
                buffer = ctypes.create_unicode_buffer(buffer_size)
                GetShortPathNameW(long_path, buffer, buffer_size)
                return WindowsSafePath(buffer.value)
        
        return self
    
    def to_extended_length_path(self) -> str:
        """Convert to extended-length path format (\\\\?\\)."""
        path_str = str(self.absolute())
        if not path_str.startswith('\\\\?\\'):
            if path_str.startswith('\\\\'):
                # UNC path
                return '\\\\?\\UNC\\' + path_str[2:]
            else:
                # Regular path
                return '\\\\?\\' + path_str
        return path_str


class PosixSafePath(SafePath):
    """POSIX-specific path (macOS/Linux)."""
    pass


class PathManager:
    """Manages application paths across platforms."""
    
    def __init__(self):
        """Initialize path manager."""
        self.detector = PlatformDetector()
        self._cache = {}
    
    def get_home_dir(self) -> SafePath:
        """Get user home directory."""
        if 'home' not in self._cache:
            self._cache['home'] = SafePath.home()
        return self._cache['home']
    
    def get_config_dir(self, app_name: str = "AurielAI") -> SafePath:
        """Get platform-specific configuration directory."""
        if 'config' not in self._cache:
            if self.detector.is_macos:
                path = self.get_home_dir() / "Library" / "Application Support" / app_name
            elif self.detector.is_windows:
                path = SafePath(os.environ.get('APPDATA', '')) / app_name
            else:  # Linux/Unix
                path = self.get_home_dir() / f".config" / app_name.lower()
            
            self._cache['config'] = path.ensure_exists()
        return self._cache['config']
    
    def get_cache_dir(self, app_name: str = "AurielAI") -> SafePath:
        """Get platform-specific cache directory."""
        if 'cache' not in self._cache:
            if self.detector.is_macos:
                path = self.get_home_dir() / "Library" / "Caches" / app_name
            elif self.detector.is_windows:
                path = SafePath(os.environ.get('LOCALAPPDATA', '')) / app_name / "Cache"
            else:  # Linux/Unix
                path = self.get_home_dir() / ".cache" / app_name.lower()
            
            self._cache['cache'] = path.ensure_exists()
        return self._cache['cache']
    
    def get_log_dir(self, app_name: str = "AurielAI") -> SafePath:
        """Get platform-specific log directory."""
        if 'log' not in self._cache:
            if self.detector.is_macos:
                path = self.get_home_dir() / "Library" / "Logs" / app_name
            elif self.detector.is_windows:
                path = SafePath(os.environ.get('LOCALAPPDATA', '')) / app_name / "Logs"
            else:  # Linux/Unix
                path = self.get_home_dir() / ".local" / "share" / app_name.lower() / "logs"
            
            self._cache['log'] = path.ensure_exists()
        return self._cache['log']
    
    def get_temp_dir(self, app_name: str = "auriel-ai") -> SafePath:
        """Get platform-specific temporary directory."""
        if 'temp' not in self._cache:
            # Use system temp directory with app-specific subdirectory
            system_temp = SafePath(tempfile.gettempdir())
            path = system_temp / app_name
            self._cache['temp'] = path.ensure_exists()
        return self._cache['temp']
    
    def get_data_dir(self, app_name: str = "AurielAI") -> SafePath:
        """Get platform-specific data directory."""
        if 'data' not in self._cache:
            if self.detector.is_macos:
                path = self.get_home_dir() / "Library" / "Application Support" / app_name / "Data"
            elif self.detector.is_windows:
                path = SafePath(os.environ.get('LOCALAPPDATA', '')) / app_name / "Data"
            else:  # Linux/Unix
                path = self.get_home_dir() / ".local" / "share" / app_name.lower()
            
            self._cache['data'] = path.ensure_exists()
        return self._cache['data']
    
    def validate_path(self, path: Union[str, Path]) -> SafePath:
        """Validate and convert a path to SafePath."""
        safe_path = SafePath(path)
        
        # Check for path traversal attempts
        try:
            safe_path.resolve()
        except (RuntimeError, ValueError):
            raise ValueError(f"Invalid path: {path}")
        
        # Check path length on Windows
        if self.detector.is_windows and not safe_path.is_safe_length():
            safe_path = safe_path.shorten_if_needed()
        
        return safe_path
    
    def join_paths(self, *paths: Union[str, Path]) -> SafePath:
        """Safely join multiple path components."""
        if not paths:
            raise ValueError("At least one path component required")
        
        result = SafePath(paths[0])
        for path in paths[1:]:
            result = result / path
        
        return self.validate_path(result)
    
    def expand_user_path(self, path: Union[str, Path]) -> SafePath:
        """Expand ~ and environment variables in path."""
        path_str = str(path)
        path_str = os.path.expanduser(path_str)
        path_str = os.path.expandvars(path_str)
        return SafePath(path_str)
    
    def list_directory(self, path: Union[str, Path], pattern: str = "*") -> List[SafePath]:
        """List directory contents with optional pattern matching."""
        directory = self.validate_path(path)
        if not directory.is_dir():
            raise ValueError(f"Not a directory: {directory}")
        
        return [SafePath(p) for p in directory.glob(pattern)]
    
    def find_files(self, root: Union[str, Path], pattern: str = "*", recursive: bool = True) -> List[SafePath]:
        """Find files matching pattern."""
        root_path = self.validate_path(root)
        glob_pattern = f"**/{pattern}" if recursive else pattern
        return [SafePath(p) for p in root_path.glob(glob_pattern) if p.is_file()]