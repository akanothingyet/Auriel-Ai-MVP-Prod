"""Configuration management for Auriel AI."""

import logging
import os
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

from .security.keychain_manager import KeychainManager

logger = logging.getLogger(__name__)


class Config:
    """Manages application configuration from environment variables and Keychain."""

    def __init__(self, env_file: Optional[str] = None) -> None:
        """Initialize configuration.

        Args:
            env_file: Path to .env file, defaults to .env in project root
        """
        # Load .env file
        if env_file:
            load_dotenv(env_file)
        else:
            # Find .env in project root
            current_dir = Path(__file__).resolve()
            project_root = current_dir.parent.parent.parent.parent
            env_path = project_root / ".env"
            if env_path.exists():
                load_dotenv(env_path)

        self.keychain = KeychainManager()
        self._cache: dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.

        Priority order:
        1. Environment variable
        2. Keychain (for API keys)
        3. Default value

        Args:
            key: Configuration key
            default: Default value if not found

        Returns:
            Configuration value
        """
        # Validate key format
        if not key or not isinstance(key, str):
            raise ValueError("Configuration key must be a non-empty string")

        # Check cache first
        if key in self._cache:
            return self._cache[key]

        # Check environment variable
        value = os.getenv(key)

        # If not found and it's an API key, check Keychain
        if not value and ("API_KEY" in key or "SECRET" in key or "TOKEN" in key):
            value = self.keychain.get_secret(key.lower())

        # Use default if still not found
        if value is None:
            value = default

        # Cache the value
        if value is not None:
            self._cache[key] = value

        return value

    def set_api_key(self, key_name: str, value: str) -> bool:
        """Store an API key securely in Keychain.

        Args:
            key_name: Name of the API key
            value: The API key value

        Returns:
            True if successful
        """
        success = self.keychain.set_secret(key_name.lower(), value)
        if success:
            # Update cache
            self._cache[key_name] = value
        return success

    @property
    def environment(self) -> str:
        """Get the current environment."""
        return self.get("ENVIRONMENT", "development")

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == "production"

    # Database configuration
    @property
    def database_url(self) -> str:
        """Get database URL."""
        return self.get("DATABASE_URL", "sqlite:///data/databases/sqlite/main/auriel_ai.db")

    @property
    def database_pool_size(self) -> int:
        """Get database pool size."""
        return int(self.get("DATABASE_POOL_SIZE", 10))

    # Redis configuration
    @property
    def redis_url(self) -> str:
        """Get Redis URL."""
        # Use service discovery for automatic URL resolution
        try:
            from backend.core.service_discovery import get_redis_url
            return self.get("REDIS_URL", get_redis_url())
        except ImportError:
            # Fallback to manual service discovery
            is_docker = (
                os.getenv('DOCKER_CONTAINER') == 'true' or
                os.getenv('KUBERNETES_SERVICE_HOST') is not None or
                os.path.exists('/.dockerenv')
            )
            password = os.getenv('REDIS_PASSWORD', 'AurielRedis2024')
            host = 'redis-ai-master:6381' if is_docker else 'localhost:6381'
            return self.get("REDIS_URL", f"redis://:{password}@{host}")

    # Logging configuration
    @property
    def log_level(self) -> str:
        """Get log level."""
        return self.get("LOG_LEVEL", "INFO")

    @property
    def log_file(self) -> Optional[str]:
        """Get log file path."""
        return self.get("LOG_FILE")

    # GPU configuration
    @property
    def enable_gpu(self) -> bool:
        """Check if GPU is enabled."""
        return self.get("ENABLE_GPU", "true").lower() == "true"

    @property
    def gpu_memory_fraction(self) -> float:
        """Get GPU memory fraction."""
        return float(self.get("GPU_MEMORY_FRACTION", 0.8))

    # Video processing configuration
    @property
    def video_temp_dir(self) -> Path:
        """Get video temporary directory."""
        return Path(self.get("VIDEO_TEMP_DIR", "data/processing/temp"))

    @property
    def video_output_dir(self) -> Path:
        """Get video output directory."""
        return Path(self.get("VIDEO_OUTPUT_DIR", "data/processing/output"))

    # API Keys
    @property
    def openai_api_key(self) -> Optional[str]:
        """Get OpenAI API key."""
        return self.get("OPENAI_API_KEY")

    @property
    def anthropic_api_key(self) -> Optional[str]:
        """Get Anthropic API key."""
        return self.get("ANTHROPIC_API_KEY")


# Global configuration instance
config = Config()