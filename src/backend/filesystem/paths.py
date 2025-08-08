"""Safe path handling utilities"""
from pathlib import Path
import os

class SafePath:
    """Safe path handling to prevent directory traversal attacks"""
    
    @staticmethod
    def join(base_path: str, *paths: str) -> str:
        """Safely join paths preventing directory traversal"""
        base = Path(base_path).resolve()
        full_path = base.joinpath(*paths).resolve()
        
        # Ensure the resolved path is within the base path
        try:
            full_path.relative_to(base)
            return str(full_path)
        except ValueError:
            raise ValueError(f"Path traversal detected: {full_path} is outside {base}")
    
    @staticmethod
    def validate(path: str) -> bool:
        """Validate a path is safe"""
        # Check for dangerous patterns
        dangerous_patterns = ['..', '~', '$', '\\x00']
        return not any(pattern in str(path) for pattern in dangerous_patterns)