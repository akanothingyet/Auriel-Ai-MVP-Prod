"""SSL/TLS certificate management for Auriel AI."""

import datetime
import logging
import socket
import ssl
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import certifi

logger = logging.getLogger(__name__)


class SSLManager:
    """Manages SSL/TLS certificates and connections."""

    def __init__(self, certs_dir: Optional[Path] = None):
        """Initialize SSL manager.

        Args:
            certs_dir: Directory to store certificates
        """
        self.certs_dir = certs_dir or Path("certs")
        self.certs_dir.mkdir(exist_ok=True)

    def create_self_signed_cert(self, hostname: str = "localhost", days: int = 365) -> Tuple[Path, Path]:
        """Create a self-signed certificate for development.

        Args:
            hostname: Hostname for the certificate
            days: Validity period in days

        Returns:
            Tuple of (cert_path, key_path)
        """
        cert_path = self.certs_dir / f"{hostname}.crt"
        key_path = self.certs_dir / f"{hostname}.key"

        # Generate private key and certificate using OpenSSL
        try:
            # Generate private key
            subprocess.run(["openssl", "genrsa", "-out", str(key_path), "2048"], check=True, capture_output=True)

            # Generate certificate
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-new",
                    "-x509",
                    "-key",
                    str(key_path),
                    "-out",
                    str(cert_path),
                    "-days",
                    str(days),
                    "-subj",
                    f"/CN={hostname}",
                ],
                check=True,
                capture_output=True,
            )

            # Set secure permissions
            key_path.chmod(0o600)
            cert_path.chmod(0o644)

            logger.info(f"Created self-signed certificate for {hostname}")
            return cert_path, key_path

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to create certificate: {e}")
            raise

    def verify_certificate(self, hostname: str, port: int = 443) -> Dict[str, Any]:
        """Verify SSL certificate for a host.

        Args:
            hostname: Host to check
            port: Port number

        Returns:
            Certificate information
        """
        context = ssl.create_default_context()

        try:
            with socket.create_connection((hostname, port), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()

                    # Extract certificate info
                    info = {
                        "subject": dict(x[0] for x in cert["subject"]),
                        "issuer": dict(x[0] for x in cert["issuer"]),
                        "version": cert["version"],
                        "serial_number": cert["serialNumber"],
                        "not_before": cert["notBefore"],
                        "not_after": cert["notAfter"],
                        "is_valid": self._check_validity(cert),
                        "days_remaining": self._days_until_expiry(cert),
                        "san": cert.get("subjectAltName", []),
                    }

                    return info

        except Exception as e:
            logger.error(f"Certificate verification failed: {e}")
            raise

    def _check_validity(self, cert: Dict) -> bool:
        """Check if certificate is currently valid."""
        not_before = datetime.datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z")
        not_after = datetime.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        now = datetime.datetime.utcnow()

        return not_before <= now <= not_after

    def _days_until_expiry(self, cert: Dict) -> int:
        """Calculate days until certificate expires."""
        not_after = datetime.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        now = datetime.datetime.utcnow()

        delta = not_after - now
        return delta.days

    def get_ssl_context(self, verify: bool = True, client_cert: Optional[Tuple[str, str]] = None) -> ssl.SSLContext:
        """Create SSL context for connections.

        Args:
            verify: Whether to verify certificates
            client_cert: Optional (cert, key) tuple for client authentication

        Returns:
            Configured SSL context
        """
        if verify:
            context = ssl.create_default_context(cafile=certifi.where())
            context.check_hostname = True
            context.verify_mode = ssl.CERT_REQUIRED
        else:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

        # Add client certificate if provided
        if client_cert:
            cert_path, key_path = client_cert
            context.load_cert_chain(cert_path, key_path)

        # Set secure options
        context.options |= ssl.OP_NO_SSLv2
        context.options |= ssl.OP_NO_SSLv3
        context.options |= ssl.OP_NO_TLSv1
        context.options |= ssl.OP_NO_TLSv1_1

        # Set minimum TLS version to 1.2
        context.minimum_version = ssl.TLSVersion.TLSv1_2

        return context

    def monitor_certificates(self) -> Dict[str, Any]:
        """Monitor all certificates in the certs directory.

        Returns:
            Status of all certificates
        """
        status = {}

        for cert_file in self.certs_dir.glob("*.crt"):
            try:
                # Read certificate
                with open(cert_file, "rb") as f:
                    cert_data = f.read()

                # Parse certificate
                ssl.PEM_cert_to_DER_cert(cert_data.decode())

                # Get certificate info
                # Note: This is simplified - in production, use cryptography library
                status[cert_file.name] = {"path": str(cert_file), "exists": True, "size": cert_file.stat().st_size}

            except Exception as e:
                status[cert_file.name] = {"path": str(cert_file), "error": str(e)}

        return status