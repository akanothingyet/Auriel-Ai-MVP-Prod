"""
Enhanced configuration management system with override mechanism.
Supports multiple configuration sources with priority-based override.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from .logging import get_logger
from .security.keychain_manager import KeychainManager

logger = get_logger(__name__)


class ConfigManager:
    """Advanced configuration manager with multiple source support and override mechanism."""

    # Configuration source priorities (higher number = higher priority)
    PRIORITY_DEFAULT = 0
    PRIORITY_FILE = 10
    PRIORITY_USER = 20
    PRIORITY_ENV = 30
    PRIORITY_OVERRIDE = 40

    def __init__(self, config_dir: Optional[str] = None):
        """Initialize the configuration manager.

        Args:
            config_dir: Base configuration directory
        """
        self.config_dir = Path(config_dir) if config_dir else Path("config")
        self.keychain = KeychainManager()
        self._config_cache: Dict[str, Any] = {}
        self._config_sources: Dict[int, Dict[str, Any]] = {}
        self._user_overrides: Dict[str, Any] = {}

        # Load configurations
        self._load_all_configs()

    def _load_all_configs(self):
        """Load all configuration sources."""
        # Load default configuration
        self._load_default_config()

        # Load environment-specific configuration
        self._load_environment_config()

        # Load user preferences
        self._load_user_preferences()

        # Load environment variables
        self._load_env_variables()

        # Build final configuration cache
        self._rebuild_cache()

    def _load_default_config(self):
        """Load default configuration files."""
        default_dir = self.config_dir / "default"
        if default_dir.exists():
            config = {}
            for config_file in default_dir.glob("*.yaml"):
                try:
                    with open(config_file, "r") as f:
                        file_config = yaml.safe_load(f) or {}
                        config = self._deep_merge(config, file_config)
                except Exception as e:
                    logger.error(f"Error loading default config {config_file}: {e}")

            self._config_sources[self.PRIORITY_DEFAULT] = config
            logger.info(f"Loaded default configuration from {default_dir}")

    def _load_environment_config(self):
        """Load environment-specific configuration."""
        env = os.getenv("AURIEL_ENV", "development")
        env_file = self.config_dir / "environments" / f"{env}.yaml"

        if env_file.exists():
            try:
                with open(env_file, "r") as f:
                    config = yaml.safe_load(f) or {}
                    self._config_sources[self.PRIORITY_FILE] = config
                    logger.info(f"Loaded {env} environment configuration")
            except Exception as e:
                logger.error(f"Error loading environment config: {e}")

    def _load_user_preferences(self):
        """Load user-specific preferences."""
        user_prefs_file = Path.home() / ".auriel_ai" / "preferences.json"

        if user_prefs_file.exists():
            try:
                with open(user_prefs_file, "r") as f:
                    prefs = json.load(f)
                    self._config_sources[self.PRIORITY_USER] = prefs
                    logger.info("Loaded user preferences")
            except Exception as e:
                logger.error(f"Error loading user preferences: {e}")

    def _load_env_variables(self):
        """Load configuration from environment variables."""
        env_config = {}

        # Load all AURIEL_ prefixed environment variables
        for key, value in os.environ.items():
            if key.startswith("AURIEL_"):
                # Convert AURIEL_SOME_KEY to some.key
                config_key = key[7:].lower().replace("_", ".")
                env_config[config_key] = self._parse_env_value(value)

        if env_config:
            self._config_sources[self.PRIORITY_ENV] = env_config
            logger.info(f"Loaded {len(env_config)} environment variables")

    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        # Try to parse as JSON first
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError):
            pass

        # Check for boolean
        if value.lower() in ("true", "false"):
            return value.lower() == "true"

        # Check for number
        try:
            if "." in value:
                return float(value)
            else:
                return int(value)
        except ValueError:
            pass

        # Return as string
        return value

    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries."""
        import copy

        result = copy.deepcopy(base)

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def _rebuild_cache(self):
        """Rebuild the configuration cache from all sources."""
        self._config_cache = {}

        # Apply configurations in priority order
        for priority in sorted(self._config_sources.keys()):
            self._config_cache = self._deep_merge(self._config_cache, self._config_sources[priority])

        # Apply user overrides last
        if self._user_overrides:
            self._config_cache = self._deep_merge(self._config_cache, self._user_overrides)

        logger.debug("Configuration cache rebuilt")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.

        Args:
            key: Configuration key (dot notation supported)
            default: Default value if not found

        Returns:
            Configuration value
        """
        # Navigate nested dictionary with dot notation
        keys = key.split(".")
        value = self._config_cache

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                # Check Keychain for sensitive values
                if any(sensitive in key.lower() for sensitive in ["api_key", "secret", "token", "password"]):
                    keychain_value = self.keychain.get_secret(key)
                    if keychain_value:
                        return keychain_value

                return default

        return value

    def set(self, key: str, value: Any, persist: bool = False):
        """Set a configuration value.

        Args:
            key: Configuration key (dot notation supported)
            value: Value to set
            persist: Whether to persist to user preferences
        """
        # Handle nested keys
        keys = key.split(".")
        target = self._user_overrides

        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]

        target[keys[-1]] = value

        # Store in override source
        if self.PRIORITY_OVERRIDE not in self._config_sources:
            self._config_sources[self.PRIORITY_OVERRIDE] = {}

        self._config_sources[self.PRIORITY_OVERRIDE] = self._user_overrides

        # Rebuild cache
        self._rebuild_cache()

        # Persist if requested
        if persist:
            self.save_user_preferences()

        logger.debug(f"Set configuration {key} = {value}")

    def override(self, overrides: Dict[str, Any]):
        """Apply multiple configuration overrides at once.

        Args:
            overrides: Dictionary of overrides to apply
        """
        self._user_overrides = self._deep_merge(self._user_overrides, overrides)
        self._config_sources[self.PRIORITY_OVERRIDE] = self._user_overrides
        self._rebuild_cache()

        logger.info(f"Applied {len(overrides)} configuration overrides")

    def save_user_preferences(self):
        """Save user preferences to disk."""
        user_prefs_dir = Path.home() / ".auriel_ai"
        user_prefs_dir.mkdir(exist_ok=True)
        user_prefs_file = user_prefs_dir / "preferences.json"

        # Combine user source and overrides
        all_prefs = {}
        if self.PRIORITY_USER in self._config_sources:
            all_prefs = self._config_sources[self.PRIORITY_USER].copy()
        all_prefs.update(self._user_overrides)

        try:
            with open(user_prefs_file, "w") as f:
                json.dump(all_prefs, f, indent=2)
            logger.info(f"Saved user preferences to {user_prefs_file}")
        except Exception as e:
            logger.error(f"Error saving user preferences: {e}")

    def reset_overrides(self):
        """Reset all configuration overrides."""
        self._user_overrides = {}
        if self.PRIORITY_OVERRIDE in self._config_sources:
            del self._config_sources[self.PRIORITY_OVERRIDE]
        self._rebuild_cache()
        logger.info("Reset all configuration overrides")

    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values."""
        return self._config_cache.copy()

    def get_source_info(self) -> List[Dict[str, Any]]:
        """Get information about all configuration sources."""
        sources = []
        priority_names = {
            self.PRIORITY_DEFAULT: "Default",
            self.PRIORITY_FILE: "Environment File",
            self.PRIORITY_USER: "User Preferences",
            self.PRIORITY_ENV: "Environment Variables",
            self.PRIORITY_OVERRIDE: "Runtime Overrides",
        }

        for priority in sorted(self._config_sources.keys()):
            sources.append(
                {
                    "priority": priority,
                    "name": priority_names.get(priority, f"Unknown ({priority})"),
                    "items": len(self._config_sources[priority]),
                }
            )

        return sources


# Convenience functions for backward compatibility
_config_manager = None


def get_config_manager() -> ConfigManager:
    """Get the global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


# Example usage
if __name__ == "__main__":
    # Create config manager
    manager = ConfigManager()

    # Get configuration values
    print(f"Environment: {manager.get('app.environment', 'development')}")
    print(f"Debug mode: {manager.get('app.debug', False)}")

    # Set override
    manager.set("app.debug", True)
    print(f"Debug mode after override: {manager.get('app.debug')}")

    # Apply multiple overrides
    manager.override({"app": {"name": "Auriel AI Pro Override", "version": "2.0.0"}})

    # Get source info
    print("\nConfiguration sources:")
    for source in manager.get_source_info():
        print(f"  {source['name']}: {source['items']} items (priority {source['priority']})")

    # Save preferences
    manager.save_user_preferences()