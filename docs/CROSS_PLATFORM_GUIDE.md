# Cross-Platform Development Guide

## Overview
Auriel AI is designed to work seamlessly on both Windows and macOS/Linux systems. This guide ensures your development team can work effectively regardless of their operating system preference.

## Platform-Specific Setup

### Windows Development Environment

#### Prerequisites Installation
```powershell
# Install Chocolatey (Windows package manager)
Set-ExecutionPolicy Bypass -Scope Process -Force
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install dependencies via Chocolatey
choco install python nodejs ffmpeg git -y

# Install Python packages
pip install -r requirements.txt
```

#### Quick Start Scripts
```batch
# Use Windows batch scripts
cd infrastructure\scripts\windows\
start-auriel.bat

# Or from root
start.bat
```

#### IDE Recommendations
- **Visual Studio Code** with Python and ESLint extensions
- **PyCharm Professional** for Python development
- **WebStorm** for frontend development

### macOS/Linux Development Environment

#### Prerequisites Installation
```bash
# macOS with Homebrew
brew install python node ffmpeg

# Ubuntu/Debian
sudo apt-get update
sudo apt-get install python3 python3-pip nodejs npm ffmpeg

# Install Python packages
pip3 install -r requirements.txt
```

#### Quick Start Scripts
```bash
# Use Unix shell scripts
cd infrastructure/scripts/unix/
./start-auriel.sh

# Or from root
./start.sh
```

#### IDE Recommendations
- **Visual Studio Code** with Python and ESLint extensions
- **PyCharm Professional** for Python development
- **WebStorm** for frontend development

## File Path Conventions

### Windows
- Use backslashes in batch files: `infrastructure\scripts\windows\`
- Python handles both: `Path("infrastructure/scripts")` works everywhere

### Unix/macOS
- Use forward slashes: `infrastructure/scripts/unix/`
- Shell scripts use Unix paths exclusively

## Line Ending Configuration

### Git Configuration (IMPORTANT)
```bash
# Configure Git to handle line endings
git config --global core.autocrlf true  # Windows
git config --global core.autocrlf input # macOS/Linux
```

### Editor Configuration
Create `.editorconfig` in project root:
```ini
root = true

[*]
end_of_line = lf
insert_final_newline = true
charset = utf-8

[*.bat]
end_of_line = crlf

[*.ps1]
end_of_line = crlf
```

## Docker Development

### Windows Docker Desktop
1. Install Docker Desktop for Windows
2. Enable WSL 2 backend for better performance
3. Allocate at least 4GB RAM in Docker settings

```powershell
# Start services
cd infrastructure\docker
docker-compose up
```

### macOS Docker Desktop
1. Install Docker Desktop for Mac
2. Allocate at least 4GB RAM in Docker preferences

```bash
# Start services
cd infrastructure/docker
docker-compose up
```

## Environment Variables

### Windows
Create `.env.windows`:
```env
PYTHONPATH=%CD%\apps\backend;%CD%\apps\ai-services
NODE_ENV=development
API_URL=http://localhost:7777
```

### Unix/macOS
Create `.env.unix`:
```env
PYTHONPATH=$PWD/apps/backend:$PWD/apps/ai-services
NODE_ENV=development
API_URL=http://localhost:7777
```

## Script Equivalents

| Task | Windows | macOS/Linux |
|------|---------|-------------|
| Start all services | `start.bat` | `./start.sh` |
| Start frontend | `scripts\windows\start-frontend.bat` | `scripts/unix/start-frontend.sh` |
| Start backend | `scripts\windows\start-backend.bat` | `scripts/unix/start-backend.sh` |
| Run tests | `scripts\windows\test.bat` | `scripts/unix/test.sh` |
| Build production | `scripts\windows\build.bat` | `scripts/unix/build.sh` |

## Python Virtual Environments

### Windows
```batch
# Create virtual environment
python -m venv venv

# Activate
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### macOS/Linux
```bash
# Create virtual environment
python3 -m venv venv

# Activate
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Common Issues & Solutions

### Issue: Script Permission Denied (Unix/macOS)
```bash
# Make scripts executable
chmod +x infrastructure/scripts/unix/*.sh
chmod +x start.sh
```

### Issue: PowerShell Execution Policy (Windows)
```powershell
# Allow script execution
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: Port Already in Use
```bash
# Windows - Find and kill process
netstat -ano | findstr :7777
taskkill /PID <PID> /F

# macOS/Linux - Find and kill process
lsof -i :7777
kill -9 <PID>
```

### Issue: FFmpeg Not Found
```bash
# Windows
choco install ffmpeg

# macOS
brew install ffmpeg

# Linux
sudo apt-get install ffmpeg
```

## Performance Optimization

### Windows
- Use WSL 2 for better Docker performance
- Disable Windows Defender real-time scanning for project folder
- Use SSD for project location

### macOS
- Use native Python instead of conda for better performance
- Allocate more RAM to Docker Desktop
- Enable file system caching

## Testing Across Platforms

### Automated Cross-Platform Testing
```yaml
# GitHub Actions workflow for both platforms
name: Cross-Platform Tests
on: [push, pull_request]
jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
      - uses: actions/setup-node@v2
      - run: npm install
      - run: npm test
```

## Team Collaboration

### Shared Development Practices
1. Always test on both platforms before merging
2. Use platform-agnostic Python code (pathlib instead of os.path)
3. Document platform-specific requirements
4. Maintain both .bat and .sh versions of scripts

### Communication
- Tag platform-specific issues: `[Windows]` or `[macOS]`
- Share platform-specific solutions in team documentation
- Regular cross-platform testing sessions

## Deployment Considerations

### Windows Server Deployment
- Use IIS with reverse proxy for production
- Windows Service for backend processes
- Task Scheduler for automated tasks

### Linux Server Deployment
- Use nginx with reverse proxy for production
- systemd for service management
- cron for scheduled tasks

## Support Resources

### Windows
- [Python on Windows FAQ](https://docs.python.org/3/faq/windows.html)
- [Node.js on Windows](https://nodejs.org/en/download/)
- [Docker Desktop for Windows](https://docs.docker.com/desktop/windows/)

### macOS/Linux
- [Homebrew Package Manager](https://brew.sh/)
- [Python Installation Guide](https://docs.python.org/3/using/unix.html)
- [Docker Desktop for Mac](https://docs.docker.com/desktop/mac/)

## Contact for Platform-Specific Issues
- Windows Issues: Create issue with `[Windows]` tag
- macOS Issues: Create issue with `[macOS]` tag
- Linux Issues: Create issue with `[Linux]` tag