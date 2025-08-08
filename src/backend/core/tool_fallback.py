"""
Fallback options for missing tools.
Provides alternative implementations when external tools are unavailable.
"""

import os
import subprocess
import tempfile
import shutil
import wave
import struct
import json
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union, Callable
from abc import ABC, abstractmethod
import logging

from .platform import PlatformDetector
from .filesystem import PathManager, SafePath
from .binary_manager import BinaryManager
from .tool_config import ToolAutoConfigurator


logger = logging.getLogger(__name__)


class FallbackProvider(ABC):
    """Abstract base class for fallback providers."""
    
    @abstractmethod
    def can_handle(self, operation: str) -> bool:
        """Check if this provider can handle the operation."""
        pass
    
    @abstractmethod
    def execute(self, operation: str, **kwargs) -> Any:
        """Execute the fallback operation."""
        pass


class FFmpegFallback(FallbackProvider):
    """Provides fallback for FFmpeg operations using Python libraries."""
    
    def __init__(self):
        self.supported_operations = {
            'get_duration': self._get_duration,
            'extract_audio': self._extract_audio,
            'get_metadata': self._get_metadata,
            'create_thumbnail': self._create_thumbnail,
            'convert_audio': self._convert_audio,
        }
    
    def can_handle(self, operation: str) -> bool:
        """Check if this operation can be handled."""
        return operation in self.supported_operations
    
    def execute(self, operation: str, **kwargs) -> Any:
        """Execute the fallback operation."""
        if operation not in self.supported_operations:
            raise ValueError(f"Unsupported operation: {operation}")
        
        return self.supported_operations[operation](**kwargs)
    
    def _get_duration(self, file_path: Path) -> float:
        """Get audio duration using wave module (WAV files only)."""
        try:
            with wave.open(str(file_path), 'rb') as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
                duration = frames / float(rate)
                return duration
        except Exception as e:
            logger.error(f"Cannot get duration without FFmpeg: {e}")
            return 0.0
    
    def _extract_audio(self, video_path: Path, audio_path: Path) -> bool:
        """Extract audio (limited functionality without FFmpeg)."""
        logger.warning("Audio extraction requires FFmpeg. Using placeholder.")
        # Create a placeholder file
        audio_path.write_text("Audio extraction requires FFmpeg")
        return False
    
    def _get_metadata(self, file_path: Path) -> Dict[str, Any]:
        """Get basic metadata without FFmpeg."""
        metadata = {
            'filename': file_path.name,
            'size': file_path.stat().st_size if file_path.exists() else 0,
            'format': file_path.suffix.lstrip('.'),
        }
        
        # Try to get WAV metadata
        if file_path.suffix.lower() == '.wav':
            try:
                with wave.open(str(file_path), 'rb') as wav_file:
                    metadata.update({
                        'channels': wav_file.getnchannels(),
                        'sample_rate': wav_file.getframerate(),
                        'bits_per_sample': wav_file.getsampwidth() * 8,
                        'duration': wav_file.getnframes() / float(wav_file.getframerate())
                    })
            except:
                pass
        
        return metadata
    
    def _create_thumbnail(self, video_path: Path, output_path: Path, time: float = 0) -> bool:
        """Create thumbnail (requires FFmpeg)."""
        logger.warning("Thumbnail creation requires FFmpeg.")
        return False
    
    def _convert_audio(self, input_path: Path, output_path: Path, format: str) -> bool:
        """Convert audio format (limited without FFmpeg)."""
        if format == 'wav' and input_path.suffix.lower() == '.wav':
            # Simple copy for WAV to WAV
            shutil.copy2(input_path, output_path)
            return True
        
        logger.warning(f"Audio conversion to {format} requires FFmpeg.")
        return False


class ImageMagickFallback(FallbackProvider):
    """Provides fallback for ImageMagick operations using PIL/Pillow."""
    
    def __init__(self):
        self.pil_available = False
        try:
            from PIL import Image
            self.pil_available = True
            self.Image = Image
        except ImportError:
            logger.warning("PIL/Pillow not available for image processing fallback")
        
        self.supported_operations = {
            'resize': self._resize,
            'convert': self._convert,
            'rotate': self._rotate,
            'crop': self._crop,
            'get_info': self._get_info,
        }
    
    def can_handle(self, operation: str) -> bool:
        """Check if this operation can be handled."""
        return self.pil_available and operation in self.supported_operations
    
    def execute(self, operation: str, **kwargs) -> Any:
        """Execute the fallback operation."""
        if not self.pil_available:
            raise RuntimeError("PIL/Pillow not available")
        
        if operation not in self.supported_operations:
            raise ValueError(f"Unsupported operation: {operation}")
        
        return self.supported_operations[operation](**kwargs)
    
    def _resize(self, input_path: Path, output_path: Path, width: int, height: int) -> bool:
        """Resize image using PIL."""
        try:
            with self.Image.open(input_path) as img:
                resized = img.resize((width, height), self.Image.Resampling.LANCZOS)
                resized.save(output_path)
            return True
        except Exception as e:
            logger.error(f"Failed to resize image: {e}")
            return False
    
    def _convert(self, input_path: Path, output_path: Path, format: str) -> bool:
        """Convert image format using PIL."""
        try:
            with self.Image.open(input_path) as img:
                # Handle transparency for JPEG
                if format.upper() == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                    # Convert to RGB
                    rgb_img = self.Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    rgb_img.paste(img, mask=img.split()[-1] if 'A' in img.mode else None)
                    img = rgb_img
                
                img.save(output_path, format=format.upper())
            return True
        except Exception as e:
            logger.error(f"Failed to convert image: {e}")
            return False
    
    def _rotate(self, input_path: Path, output_path: Path, degrees: float) -> bool:
        """Rotate image using PIL."""
        try:
            with self.Image.open(input_path) as img:
                rotated = img.rotate(degrees, expand=True)
                rotated.save(output_path)
            return True
        except Exception as e:
            logger.error(f"Failed to rotate image: {e}")
            return False
    
    def _crop(self, input_path: Path, output_path: Path, 
              x: int, y: int, width: int, height: int) -> bool:
        """Crop image using PIL."""
        try:
            with self.Image.open(input_path) as img:
                cropped = img.crop((x, y, x + width, y + height))
                cropped.save(output_path)
            return True
        except Exception as e:
            logger.error(f"Failed to crop image: {e}")
            return False
    
    def _get_info(self, input_path: Path) -> Dict[str, Any]:
        """Get image information using PIL."""
        try:
            with self.Image.open(input_path) as img:
                return {
                    'format': img.format,
                    'mode': img.mode,
                    'size': img.size,
                    'width': img.width,
                    'height': img.height,
                }
        except Exception as e:
            logger.error(f"Failed to get image info: {e}")
            return {}


class GitFallback(FallbackProvider):
    """Provides basic Git operations without Git installed."""
    
    def __init__(self):
        self.supported_operations = {
            'init': self._init,
            'add_gitignore': self._add_gitignore,
            'get_status': self._get_status,
        }
    
    def can_handle(self, operation: str) -> bool:
        """Check if this operation can be handled."""
        return operation in self.supported_operations
    
    def execute(self, operation: str, **kwargs) -> Any:
        """Execute the fallback operation."""
        if operation not in self.supported_operations:
            raise ValueError(f"Unsupported operation: {operation}")
        
        return self.supported_operations[operation](**kwargs)
    
    def _init(self, path: Path) -> bool:
        """Create a basic .git directory structure."""
        try:
            git_dir = path / '.git'
            git_dir.mkdir(exist_ok=True)
            
            # Create basic structure
            (git_dir / 'objects').mkdir(exist_ok=True)
            (git_dir / 'refs' / 'heads').mkdir(parents=True, exist_ok=True)
            (git_dir / 'config').write_text('[core]\n\trepositoryformatversion = 0\n')
            (git_dir / 'HEAD').write_text('ref: refs/heads/main\n')
            (git_dir / 'description').write_text('Unnamed repository\n')
            
            return True
        except Exception as e:
            logger.error(f"Failed to initialize git repository: {e}")
            return False
    
    def _add_gitignore(self, path: Path, patterns: List[str]) -> bool:
        """Add patterns to .gitignore."""
        try:
            gitignore_path = path / '.gitignore'
            existing = set()
            
            if gitignore_path.exists():
                existing = set(gitignore_path.read_text().splitlines())
            
            # Add new patterns
            all_patterns = existing.union(patterns)
            gitignore_path.write_text('\n'.join(sorted(all_patterns)) + '\n')
            
            return True
        except Exception as e:
            logger.error(f"Failed to update .gitignore: {e}")
            return False
    
    def _get_status(self, path: Path) -> Dict[str, Any]:
        """Get basic repository status."""
        git_dir = path / '.git'
        
        if not git_dir.exists():
            return {'initialized': False}
        
        return {
            'initialized': True,
            'warning': 'Git not installed - limited functionality'
        }


class ToolFallbackManager:
    """Manages fallback options for missing tools."""
    
    def __init__(self):
        """Initialize fallback manager."""
        self.detector = PlatformDetector()
        self.binary_manager = BinaryManager()
        self.tool_config = ToolAutoConfigurator()
        
        # Register fallback providers
        self.providers: Dict[str, FallbackProvider] = {
            'ffmpeg': FFmpegFallback(),
            'imagemagick': ImageMagickFallback(),
            'convert': ImageMagickFallback(),  # ImageMagick convert command
            'git': GitFallback(),
        }
        
        # Cache for tool availability
        self._tool_available: Dict[str, bool] = {}
    
    def is_tool_available(self, tool_name: str) -> bool:
        """Check if a tool is available."""
        if tool_name in self._tool_available:
            return self._tool_available[tool_name]
        
        available = self.binary_manager.find_tool(tool_name) is not None
        self._tool_available[tool_name] = available
        return available
    
    def has_fallback(self, tool_name: str, operation: str) -> bool:
        """Check if a fallback exists for a tool operation."""
        if tool_name not in self.providers:
            return False
        
        return self.providers[tool_name].can_handle(operation)
    
    def execute_with_fallback(self, tool_name: str, operation: str, 
                            primary_func: Callable, **kwargs) -> Any:
        """Execute operation with fallback if primary tool is missing."""
        # Try primary function first if tool is available
        if self.is_tool_available(tool_name):
            try:
                return primary_func(**kwargs)
            except Exception as e:
                logger.warning(f"Primary tool {tool_name} failed: {e}")
        
        # Try fallback
        if self.has_fallback(tool_name, operation):
            logger.info(f"Using fallback for {tool_name} {operation}")
            return self.providers[tool_name].execute(operation, **kwargs)
        
        # No fallback available
        raise RuntimeError(f"Tool '{tool_name}' not available and no fallback for '{operation}'")
    
    def get_alternative_tools(self, tool_name: str) -> List[Dict[str, str]]:
        """Get alternative tools that can perform similar functions."""
        alternatives = {
            'ffmpeg': [
                {'name': 'avconv', 'package': 'libav-tools', 'description': 'FFmpeg fork'},
                {'name': 'sox', 'package': 'sox', 'description': 'Audio processing'},
                {'name': 'mplayer', 'package': 'mplayer', 'description': 'Media player with encoding'},
            ],
            'imagemagick': [
                {'name': 'graphicsmagick', 'package': 'graphicsmagick', 'description': 'ImageMagick fork'},
                {'name': 'pil/pillow', 'package': 'pillow', 'description': 'Python imaging library'},
                {'name': 'vips', 'package': 'libvips', 'description': 'Fast image processing'},
            ],
            'git': [
                {'name': 'mercurial', 'package': 'mercurial', 'description': 'Distributed VCS'},
                {'name': 'svn', 'package': 'subversion', 'description': 'Centralized VCS'},
            ],
            'docker': [
                {'name': 'podman', 'package': 'podman', 'description': 'Daemonless container engine'},
                {'name': 'containerd', 'package': 'containerd', 'description': 'Container runtime'},
            ],
        }
        
        return alternatives.get(tool_name, [])
    
    def suggest_installation(self, tool_name: str) -> Dict[str, Any]:
        """Suggest installation methods for a missing tool."""
        suggestions = self.binary_manager.get_install_instructions(tool_name)
        
        # Add alternatives
        alternatives = self.get_alternative_tools(tool_name)
        if alternatives:
            suggestions['alternatives'] = alternatives
        
        # Add fallback info
        if tool_name in self.providers:
            operations = list(self.providers[tool_name].supported_operations.keys())
            suggestions['fallback_operations'] = operations
        
        return suggestions
    
    def create_wrapper_script(self, tool_name: str, output_path: Path) -> bool:
        """Create a wrapper script that uses fallbacks."""
        if tool_name not in self.providers:
            return False
        
        # Generate wrapper script
        if self.detector.is_windows:
            script = f"""@echo off
REM Wrapper script for {tool_name} with fallback support

python -c "
import sys
from pathlib import Path
sys.path.insert(0, r'{Path(__file__).parent.parent}')
from backend.core.tool_fallback import execute_wrapped_command
execute_wrapped_command('{tool_name}', sys.argv[1:])
" %*
"""
        else:
            script = f"""#!/bin/bash
# Wrapper script for {tool_name} with fallback support

python3 -c "
import sys
from pathlib import Path
sys.path.insert(0, '{Path(__file__).parent.parent}')
from backend.core.tool_fallback import execute_wrapped_command
execute_wrapped_command('{tool_name}', sys.argv[1:])
" "$@"
"""
        
        output_path.write_text(script)
        
        if not self.detector.is_windows:
            os.chmod(output_path, 0o755)
        
        return True
    
    def get_fallback_report(self) -> Dict[str, Any]:
        """Generate a report of available fallbacks."""
        report = {
            'platform': self.detector.get_platform_string(),
            'fallback_providers': {},
            'missing_tools': [],
            'available_fallbacks': {}
        }
        
        # Check each tool
        for tool_name, provider in self.providers.items():
            available = self.is_tool_available(tool_name)
            
            if not available:
                report['missing_tools'].append(tool_name)
            
            # List supported operations
            operations = []
            if hasattr(provider, 'supported_operations'):
                operations = list(provider.supported_operations.keys())
            
            report['fallback_providers'][tool_name] = {
                'tool_available': available,
                'fallback_operations': operations,
                'provider_class': provider.__class__.__name__
            }
        
        return report


def execute_wrapped_command(tool_name: str, args: List[str]) -> None:
    """Execute a command with fallback support (for wrapper scripts)."""
    manager = ToolFallbackManager()
    
    # Map command line args to operations
    # This is a simplified example - real implementation would need proper parsing
    if tool_name == 'ffmpeg' and len(args) >= 2:
        if '-i' in args:
            # Simple input file detection
            operation = 'get_metadata'
            input_idx = args.index('-i') + 1
            if input_idx < len(args):
                input_file = Path(args[input_idx])
                result = manager.execute_with_fallback(
                    tool_name, operation,
                    lambda: None,  # No primary func in wrapper
                    file_path=input_file
                )
                print(json.dumps(result, indent=2))
    else:
        print(f"Fallback wrapper for {tool_name} - limited functionality")
        print(f"Arguments: {args}")


# Convenience functions
def get_fallback_manager() -> ToolFallbackManager:
    """Get a configured fallback manager instance."""
    return ToolFallbackManager()


def check_tool_or_fallback(tool_name: str, operation: str = None) -> Dict[str, Any]:
    """Check if tool is available or if fallback exists."""
    manager = get_fallback_manager()
    
    result = {
        'tool': tool_name,
        'available': manager.is_tool_available(tool_name),
        'fallback_available': False,
        'alternatives': manager.get_alternative_tools(tool_name)
    }
    
    if operation and not result['available']:
        result['fallback_available'] = manager.has_fallback(tool_name, operation)
    
    return result