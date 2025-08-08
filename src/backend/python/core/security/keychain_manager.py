"""macOS Keychain integration for secure secrets management."""

import logging
import subprocess
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class KeychainManager:
    """Manages secure storage of secrets using macOS Keychain."""

    def __init__(self, service_name: str = "AurielAI") -> None:
        """Initialize the Keychain manager.

        Args:
            service_name: The service name to use in Keychain entries
        """
        self.service_name = service_name

    def set_secret(self, account: str, password: str) -> bool:
        """Store a secret in the macOS Keychain.

        Args:
            account: The account/key name
            password: The secret value to store

        Returns:
            True if successful, False otherwise
        """
        try:
            # Delete existing entry if it exists
            self.delete_secret(account)

            # Add new entry
            cmd = [
                "security",
                "add-generic-password",
                "-a",
                account,
                "-s",
                self.service_name,
                "-w",
                password,
                "-A",  # Allow access by any application
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                logger.info(f"Successfully stored secret for account: {account}")
                return True
            else:
                logger.error(f"Failed to store secret: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Error storing secret: {e}")
            return False

    def get_secret(self, account: str) -> Optional[str]:
        """Retrieve a secret from the macOS Keychain.

        Args:
            account: The account/key name

        Returns:
            The secret value if found, None otherwise
        """
        try:
            cmd = [
                "security",
                "find-generic-password",
                "-a",
                account,
                "-s",
                self.service_name,
                "-w",  # Output password only
            ]

            result = subprocess.run(cmd, capture_output=True, text=True)

            if result.returncode == 0:
                return result.stdout.strip()
            else:
                logger.debug(f"Secret not found for account: {account}")
                return None

        except Exception as e:
            logger.error(f"Error retrieving secret: {e}")
            return None

    def delete_secret(self, account: str) -> bool:
        """Delete a secret from the macOS Keychain.

        Args:
            account: The account/key name

        Returns:
            True if successful or not found, False on error
        """
        try:
            cmd = ["security", "delete-generic-password", "-a", account, "-s", self.service_name]

            result = subprocess.run(cmd, capture_output=True, text=True)

            # Return code 44 means item not found, which is okay
            if result.returncode == 0 or result.returncode == 44:
                return True
            else:
                logger.error(f"Failed to delete secret: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"Error deleting secret: {e}")
            return False

    def list_accounts(self) -> list[str]:
        """List all accounts for this service in Keychain.

        Returns:
            List of account names
        """
        try:
            cmd = ["security", "find-generic-password", "-s", self.service_name, "-g"]  # Get password attributes

            result = subprocess.run(cmd, capture_output=True, text=True)

            accounts = []
            for line in result.stderr.split("\n"):
                if '"acct"<blob>=' in line:
                    account = line.split('"acct"<blob>=')[1].strip('"')
                    accounts.append(account)

            return accounts

        except Exception as e:
            logger.error(f"Error listing accounts: {e}")
            return []

    def store_api_keys(self, api_keys: Dict[str, str]) -> bool:
        """Store multiple API keys at once.

        Args:
            api_keys: Dictionary of key names to values

        Returns:
            True if all keys stored successfully
        """
        success = True
        for key_name, key_value in api_keys.items():
            if not self.set_secret(f"api_key_{key_name}", key_value):
                success = False
        return success

    def get_api_key(self, key_name: str) -> Optional[str]:
        """Get an API key by name.

        Args:
            key_name: Name of the API key

        Returns:
            The API key value if found
        """
        return self.get_secret(f"api_key_{key_name}")