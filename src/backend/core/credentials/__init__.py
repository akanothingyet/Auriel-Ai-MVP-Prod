"""
Cross-platform credential management for Auriel AI.
Provides secure storage for API keys and passwords.
"""

from .interface import CredentialInterface, Credential
from .manager import CredentialManager

__all__ = ['CredentialInterface', 'Credential', 'CredentialManager']