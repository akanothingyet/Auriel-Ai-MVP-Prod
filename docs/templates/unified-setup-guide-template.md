# Auriel AI Setup Guide

Complete setup guide for Auriel AI MVP - consolidates all platform-specific instructions.

## Prerequisites

### System Requirements
- macOS 10.15+ / Ubuntu 18.04+ / Windows 10+
- Docker Desktop 4.0+
- Node.js 18+ and npm 8+
- Python 3.10+
- Git

### Hardware Requirements
- 16GB RAM minimum (32GB recommended)
- 100GB free disk space
- GPU optional but recommended for AI processing

## Quick Start (5 minutes)

### 1. Clone Repository
```bash
git clone [repository-url]
cd auriel-ai-mvp-mvp
```

### 2. Environment Setup
```bash
# Copy environment template
cp .env.template .env

# Edit with your settings
# [Platform-specific editor commands]
```

### 3. Start Services
```bash
# macOS/Linux
./start-auriel-ai.sh

# Windows
start-auriel-ai.bat
```

### 4. Verify Installation
Open http://localhost:3000 and verify the dashboard loads.

## Detailed Setup

### macOS Setup
[Content from macos-setup.md]

### Linux/Ubuntu Setup
[Content from setup-guide.md]

### Windows Setup
[Content from docker-setup.md]

### Docker Setup
[Content from docker-setup.md]

## Platform-Specific Configurations

### macOS Specifics
- Keychain integration for secure credentials
- FFmpeg installation via Homebrew
- macOS permissions for video processing

### Linux Specifics
- Package manager setup
- GPU driver configuration
- Service configuration

### Windows Specifics
- WSL2 configuration
- Windows Defender exclusions
- Path configuration

## Troubleshooting

### Common Issues
[Consolidated from all setup guides]

### Platform-Specific Issues
[Platform-specific troubleshooting sections]

## Next Steps
- [Link to complete setup verification]
- [Link to team onboarding]
- [Link to development guide]

---
*This guide consolidates: setup-guide.md, quick-setup.md, complete-setup.md, docker-setup.md, macos-setup.md*