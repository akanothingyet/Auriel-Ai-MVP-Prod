# File Permissions Standard for Auriel AI

This document defines the file permission standards for the Auriel AI project to ensure security and proper access control.

## General Principles

1. **Principle of Least Privilege**: Files should have the minimum permissions necessary
2. **No World-Writable Files**: No files should be writable by everyone (no 777 permissions)
3. **Sensitive Files Protected**: Configuration and secret files must be readable only by owner
4. **Executable Permissions**: Only scripts that need to be executed should have execute permission

## Permission Standards by File Type

### Configuration Files
- `.env` files: `600` (rw-------)
- `.env.example`: `644` (rw-r--r--)
- `config/*.json`: `640` (rw-r-----)
- `config/*.yaml`: `640` (rw-r-----)

### Secret/Key Files
- `*.pem`: `600` (rw-------)
- `*.key`: `600` (rw-------)
- `*.p12`: `600` (rw-------)
- `*.crt`: `644` (rw-r--r--)
- `certs/*`: `600` for keys, `644` for certificates

### Source Code
- `*.py`: `644` (rw-r--r--)
- `*.cpp`, `*.h`, `*.mm`: `644` (rw-r--r--)
- `*.js`, `*.ts`: `644` (rw-r--r--)

### Scripts
- `*.sh`: `755` (rwxr-xr-x) if executable, `644` otherwise
- Python scripts with shebang: `755` (rwxr-xr-x)
- Development scripts: `755` (rwxr-xr-x)

### Data Files
- Database files: `640` (rw-r-----)
- Log files: `640` (rw-r-----)
- Temporary files: `600` (rw-------)
- Cache files: `640` (rw-r-----)

### Directories
- Source directories: `755` (rwxr-xr-x)
- Config directories: `750` (rwxr-x---)
- Data directories: `750` (rwxr-x---)
- Log directories: `750` (rwxr-x---)
- Secret/cert directories: `700` (rwx------)

## Implementation

### Checking Permissions
```bash
# Check all file permissions
find . -type f -exec ls -la {} \; | grep -v "^d"

# Find world-writable files (security risk)
find . -type f -perm -o+w

# Find files with incorrect permissions
find . -name "*.env" ! -perm 600
find . -name "*.key" ! -perm 600
find . -name "*.pem" ! -perm 600
```

### Setting Correct Permissions
```bash
# Set configuration file permissions
find . -name ".env*" -not -name ".env.example" -exec chmod 600 {} \;
find config -name "*.json" -o -name "*.yaml" -exec chmod 640 {} \;

# Set secret file permissions
find . -name "*.key" -o -name "*.pem" -exec chmod 600 {} \;
find . -name "*.crt" -exec chmod 644 {} \;

# Set script permissions
find scripts -name "*.sh" -exec chmod 755 {} \;
find scripts -name "*.py" -exec chmod 755 {} \;

# Set directory permissions
find . -type d -name "config" -exec chmod 750 {} \;
find . -type d -name "data" -exec chmod 750 {} \;
find . -type d -name "logs" -exec chmod 750 {} \;
find . -type d -name "certs" -exec chmod 700 {} \;
```

### Automated Permission Checking

The security audit script (`scripts/security/security_audit.py`) automatically checks for:
- World-readable sensitive files
- Incorrect permissions on configuration files
- Overly permissive directory permissions

### Git and Permissions

Note: Git does not preserve full file permissions. Only the executable bit is preserved.

To ensure correct permissions after cloning:
1. Run the setup script: `./scripts/dev/setup.sh`
2. Or manually run: `./scripts/security/fix_permissions.sh`

### Platform Differences

#### macOS
- Uses POSIX permissions
- Additional ACLs can be set with `chmod +a`
- Keychain Access provides additional security layer

#### Linux
- Uses POSIX permissions
- SELinux or AppArmor may provide additional security
- Consider using `setfacl` for advanced permissions

#### Windows
- Different permission model (NTFS ACLs)
- Use appropriate Windows security settings
- Consider using WSL for development

## Enforcement

1. Pre-commit hooks check for sensitive files with wrong permissions
2. CI/CD pipeline validates permissions before deployment
3. Security audit script runs regular permission checks
4. Documentation for developers on secure file handling

## Emergency Response

If incorrect permissions are detected:
1. Immediately fix permissions using the scripts above
2. Check if sensitive data was exposed
3. Rotate any potentially compromised secrets
4. Review access logs for unauthorized access
5. Update security audit log