#!/bin/bash

# Generate self-signed SSL certificates for Auriel AI development
# This script creates SSL certificates for local development use

SSL_DIR="./ssl"
CERT_DIR="${SSL_DIR}/certs"
KEY_DIR="${SSL_DIR}/private"

# Create directories if they don't exist
mkdir -p "${CERT_DIR}"
mkdir -p "${KEY_DIR}"

# Generate private key
openssl genrsa -out "${KEY_DIR}/auriel-ai.key" 2048

# Generate certificate signing request
openssl req -new -key "${KEY_DIR}/auriel-ai.key" -out "${SSL_DIR}/auriel-ai.csr" \
    -subj "/C=US/ST=CA/L=San Francisco/O=Auriel AI/CN=auriel-ai.local"

# Generate self-signed certificate
openssl x509 -req -days 365 -in "${SSL_DIR}/auriel-ai.csr" \
    -signkey "${KEY_DIR}/auriel-ai.key" -out "${CERT_DIR}/auriel-ai.crt"

# Set appropriate permissions
chmod 600 "${KEY_DIR}/auriel-ai.key"
chmod 644 "${CERT_DIR}/auriel-ai.crt"

# Clean up CSR
rm "${SSL_DIR}/auriel-ai.csr"

echo "SSL certificates generated successfully!"
echo "Certificate: ${CERT_DIR}/auriel-ai.crt"
echo "Private Key: ${KEY_DIR}/auriel-ai.key"
echo ""
echo "To enable HTTPS in nginx:"
echo "1. Uncomment the SSL configuration in config/nginx/nginx.conf"
echo "2. Uncomment the HTTPS port (443) in docker-compose.production.yml"
echo "3. Restart the nginx service"