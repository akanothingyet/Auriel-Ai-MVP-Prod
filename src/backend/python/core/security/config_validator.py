"""
Security configuration validator for Auriel AI.
Ensures all security settings are properly configured and validated.
"""

from pathlib import Path
from typing import Any, Dict

import yaml

from ..logging import get_logger

logger = get_logger(__name__)


class SecurityConfigValidator:
    """Validates security configuration settings."""

    REQUIRED_SECURITY_KEYS = [
        "security.session.timeout_minutes",
        "security.rate_limiting.enabled",
        "security.rate_limiting.default_limit",
        "security.validation.max_upload_size_mb",
        "security.file_security.secure_delete_passes",
        "security.api.require_authentication",
        "security.logging.log_sensitive_data",
    ]

    ALLOWED_VIDEO_EXTENSIONS = [".mp4", ".mov", ".avi", ".mkv", ".webm", ".flv", ".wmv", ".mpg", ".mpeg"]
    ALLOWED_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"]

    def __init__(self, config_path: str = None):
        """Initialize the security config validator.

        Args:
            config_path: Path to the configuration directory
        """
        self.config_path = Path(config_path) if config_path else Path("config")
        self.security_config = {}

    def load_security_config(self, environment: str = "development") -> Dict[str, Any]:
        """Load and validate security configuration.

        Args:
            environment: The environment to load config for

        Returns:
            Validated security configuration

        Raises:
            ValueError: If configuration is invalid
        """
        # Load default security config
        default_config_path = self.config_path / "default" / "security.yaml"
        if not default_config_path.exists():
            raise ValueError(f"Default security config not found at {default_config_path}")

        with open(default_config_path, "r") as f:
            default_config = yaml.safe_load(f)

        # Load environment-specific config
        env_config_path = self.config_path / "environments" / f"{environment}.yaml"
        env_config = {}
        if env_config_path.exists():
            with open(env_config_path, "r") as f:
                env_config = yaml.safe_load(f)

        # Merge configs (environment overrides default)
        merged_config = self._merge_configs(default_config, env_config)

        # If env_config has security section, deep merge it
        if "security" in env_config and "security" in merged_config:
            merged_config["security"] = self._merge_configs(
                default_config.get("security", {}), env_config.get("security", {})
            )

        self.security_config = merged_config

        # Validate the configuration
        self._validate_config()

        logger.info(f"Security configuration loaded and validated for {environment} environment")
        return self.security_config

    def _merge_configs(self, default: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively merge configuration dictionaries.

        Args:
            default: Default configuration
            override: Override configuration

        Returns:
            Merged configuration
        """
        import copy

        result = copy.deepcopy(default)

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value

        return result

    def _validate_config(self):
        """Validate the security configuration."""
        # Check required keys
        for key_path in self.REQUIRED_SECURITY_KEYS:
            value = self._get_nested_value(key_path)
            if value is None:
                raise ValueError(f"Required security configuration key missing: {key_path}")

        # Validate specific settings
        security = self.security_config.get("security", {})

        # Session timeout must be positive
        session_timeout = security.get("session", {}).get("timeout_minutes", 0)
        if session_timeout <= 0:
            raise ValueError("Session timeout must be positive")

        # Rate limit must be positive
        rate_limit = security.get("rate_limiting", {}).get("default_limit", 0)
        if rate_limit <= 0:
            raise ValueError("Rate limit must be positive")

        # Upload size must be reasonable
        max_upload = security.get("validation", {}).get("max_upload_size_mb", 0)
        if max_upload <= 0 or max_upload > 50000:  # Max 50GB
            raise ValueError("Upload size must be between 1MB and 50GB")

        # Validate file extensions
        allowed_video = security.get("validation", {}).get("allowed_video_extensions", [])
        for ext in allowed_video:
            if ext not in self.ALLOWED_VIDEO_EXTENSIONS:
                raise ValueError(f"Invalid video extension: {ext}")

        # Validate secure delete passes
        delete_passes = security.get("file_security", {}).get("secure_delete_passes", 0)
        if delete_passes < 1 or delete_passes > 10:
            raise ValueError("Secure delete passes must be between 1 and 10")

        logger.info("Security configuration validation passed")

    def _get_nested_value(self, key_path: str) -> Any:
        """Get a nested value from the config using dot notation.

        Args:
            key_path: Dot-separated path to the value

        Returns:
            The value at the path or None
        """
        keys = key_path.split(".")
        value = self.security_config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None

        return value

    def get_security_setting(self, key_path: str, default: Any = None) -> Any:
        """Get a specific security setting.

        Args:
            key_path: Dot-separated path to the setting
            default: Default value if not found

        Returns:
            The setting value or default
        """
        value = self._get_nested_value(key_path)
        return value if value is not None else default


# Example usage
if __name__ == "__main__":
    validator = SecurityConfigValidator()
    config = validator.load_security_config("development")
    print("Security configuration loaded successfully")
    print(f"Session timeout: {validator.get_security_setting('security.session.timeout_minutes')} minutes")
    print(f"Rate limit: {validator.get_security_setting('security.rate_limiting.default_limit')} requests")