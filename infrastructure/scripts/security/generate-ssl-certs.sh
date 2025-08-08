#!/bin/bash

# SSL Certificate Generation Script for Auriel AI
# Generates self-signed certificates for development and production setup

set -e

# Configuration
CERT_DIR="/etc/ssl/auriel-ai"
DOMAIN="auriel-ai.local"
COUNTRY="US"
STATE="California"
CITY="San Francisco"
ORG="Auriel AI"
OU="DevOps"
EMAIL="admin@auriel-ai.local"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🔐 Auriel AI SSL Certificate Generator${NC}"
echo "======================================"

# Check if running as root for system-wide installation
if [[ $EUID -ne 0 ]]; then
    echo -e "${YELLOW}⚠️  Not running as root. Certificates will be created locally.${NC}"
    CERT_DIR="./ssl-certificates"
fi

# Create certificate directory
mkdir -p "$CERT_DIR"
chmod 755 "$CERT_DIR"

echo -e "${GREEN}📁 Creating certificates in: $CERT_DIR${NC}"

# Generate private key
echo -e "${GREEN}🔑 Generating private key...${NC}"
openssl genrsa -out "$CERT_DIR/auriel-ai.key" 4096
chmod 600 "$CERT_DIR/auriel-ai.key"

# Generate certificate signing request
echo -e "${GREEN}📝 Creating certificate signing request...${NC}"
openssl req -new -key "$CERT_DIR/auriel-ai.key" \
    -out "$CERT_DIR/auriel-ai.csr" \
    -subj "/C=$COUNTRY/ST=$STATE/L=$CITY/O=$ORG/OU=$OU/CN=$DOMAIN/emailAddress=$EMAIL"

# Create certificate extensions file
cat > "$CERT_DIR/auriel-ai.ext" << EOF
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, nonRepudiation, keyEncipherment, dataEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = $DOMAIN
DNS.2 = localhost
DNS.3 = *.auriel-ai.local
IP.1 = 127.0.0.1
IP.2 = ::1
EOF

# Generate self-signed certificate
echo -e "${GREEN}🏆 Generating self-signed certificate...${NC}"
openssl x509 -req -in "$CERT_DIR/auriel-ai.csr" \
    -signkey "$CERT_DIR/auriel-ai.key" \
    -out "$CERT_DIR/auriel-ai.crt" \
    -days 365 \
    -extensions v3_req \
    -extfile "$CERT_DIR/auriel-ai.ext"

# Generate DH parameters for perfect forward secrecy
echo -e "${GREEN}🔒 Generating DH parameters (this may take a while)...${NC}"
openssl dhparam -out "$CERT_DIR/dhparam.pem" 2048

# Create combined certificate file
echo -e "${GREEN}📋 Creating combined certificate file...${NC}"
cat "$CERT_DIR/auriel-ai.crt" > "$CERT_DIR/auriel-ai-fullchain.crt"

# Set proper permissions
chmod 644 "$CERT_DIR/auriel-ai.crt"
chmod 644 "$CERT_DIR/auriel-ai-fullchain.crt"
chmod 644 "$CERT_DIR/dhparam.pem"
chmod 600 "$CERT_DIR/auriel-ai.key"

# Generate certificate information
echo -e "${GREEN}📊 Certificate Information:${NC}"
openssl x509 -in "$CERT_DIR/auriel-ai.crt" -text -noout | grep -E "(Subject:|DNS:|IP Address:|Not Before|Not After)"

# Create nginx SSL configuration snippet
cat > "$CERT_DIR/nginx-ssl-config.conf" << EOF
# SSL Certificate Configuration for Nginx
ssl_certificate $CERT_DIR/auriel-ai.crt;
ssl_certificate_key $CERT_DIR/auriel-ai.key;
ssl_dhparam $CERT_DIR/dhparam.pem;

# Modern SSL Configuration
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305;
ssl_prefer_server_ciphers off;

ssl_session_cache shared:SSL:10m;
ssl_session_timeout 1d;
ssl_session_tickets off;

# OCSP Stapling
ssl_stapling on;
ssl_stapling_verify on;

# Security Headers
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
EOF

# Create Apache SSL configuration snippet
cat > "$CERT_DIR/apache-ssl-config.conf" << EOF
# SSL Certificate Configuration for Apache
SSLCertificateFile $CERT_DIR/auriel-ai.crt
SSLCertificateKeyFile $CERT_DIR/auriel-ai.key

# Modern SSL Configuration
SSLProtocol all -SSLv3 -TLSv1 -TLSv1.1
SSLCipherSuite ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305
SSLHonorCipherOrder off

# Security Headers
Header always set Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"
EOF

# Create certificate validation script
cat > "$CERT_DIR/validate-cert.sh" << 'EOF'
#!/bin/bash
# Certificate validation script

CERT_FILE="./auriel-ai.crt"
KEY_FILE="./auriel-ai.key"

echo "🔍 Validating SSL Certificate..."

# Check certificate validity
if openssl x509 -in "$CERT_FILE" -noout -checkend 86400; then
    echo "✅ Certificate is valid and not expiring within 24 hours"
else
    echo "❌ Certificate is invalid or expiring soon"
    exit 1
fi

# Check key pair match
CERT_HASH=$(openssl x509 -noout -modulus -in "$CERT_FILE" | openssl md5)
KEY_HASH=$(openssl rsa -noout -modulus -in "$KEY_FILE" | openssl md5)

if [ "$CERT_HASH" = "$KEY_HASH" ]; then
    echo "✅ Certificate and private key match"
else
    echo "❌ Certificate and private key do not match"
    exit 1
fi

# Display certificate details
echo "📋 Certificate Details:"
openssl x509 -in "$CERT_FILE" -text -noout | grep -E "(Subject:|Issuer:|Not Before|Not After|DNS:|IP Address:)"

echo "✅ Certificate validation complete"
EOF

chmod +x "$CERT_DIR/validate-cert.sh"

# Create renewal script
cat > "$CERT_DIR/renew-cert.sh" << EOF
#!/bin/bash
# Certificate renewal script

CERT_DIR="$CERT_DIR"
DOMAIN="$DOMAIN"

echo "🔄 Renewing SSL Certificate for \$DOMAIN..."

# Backup old certificates
cp "\$CERT_DIR/auriel-ai.crt" "\$CERT_DIR/auriel-ai.crt.bak"
cp "\$CERT_DIR/auriel-ai.key" "\$CERT_DIR/auriel-ai.key.bak"

# Generate new certificate (reusing existing key)
openssl req -new -key "\$CERT_DIR/auriel-ai.key" \\
    -out "\$CERT_DIR/auriel-ai.csr" \\
    -subj "/C=$COUNTRY/ST=$STATE/L=$CITY/O=$ORG/OU=$OU/CN=\$DOMAIN/emailAddress=$EMAIL"

openssl x509 -req -in "\$CERT_DIR/auriel-ai.csr" \\
    -signkey "\$CERT_DIR/auriel-ai.key" \\
    -out "\$CERT_DIR/auriel-ai.crt" \\
    -days 365 \\
    -extensions v3_req \\
    -extfile "\$CERT_DIR/auriel-ai.ext"

echo "✅ Certificate renewed successfully"

# Restart nginx (uncomment if needed)
# systemctl reload nginx
EOF

chmod +x "$CERT_DIR/renew-cert.sh"

# Summary
echo ""
echo -e "${GREEN}✅ SSL Certificate Generation Complete!${NC}"
echo "======================================"
echo -e "📁 Certificate Directory: ${YELLOW}$CERT_DIR${NC}"
echo -e "🏆 Certificate File: ${YELLOW}$CERT_DIR/auriel-ai.crt${NC}"
echo -e "🔑 Private Key File: ${YELLOW}$CERT_DIR/auriel-ai.key${NC}"
echo -e "🔒 DH Parameters: ${YELLOW}$CERT_DIR/dhparam.pem${NC}"
echo ""
echo -e "${GREEN}📋 Configuration Files Created:${NC}"
echo -e "   • nginx-ssl-config.conf"
echo -e "   • apache-ssl-config.conf"
echo -e "   • validate-cert.sh"
echo -e "   • renew-cert.sh"
echo ""
echo -e "${YELLOW}⚠️  Next Steps:${NC}"
echo "1. Copy certificates to your web server"
echo "2. Update your nginx/apache configuration"
echo "3. Test SSL configuration with: ./validate-cert.sh"
echo "4. Set up automatic renewal with cron if needed"
echo ""
echo -e "${GREEN}🔗 Trust Certificate (for development):${NC}"
echo "   macOS: sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain $CERT_DIR/auriel-ai.crt"
echo "   Linux: sudo cp $CERT_DIR/auriel-ai.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates"
echo ""