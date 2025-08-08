# FFmpeg Installation Guide for Auriel AI

FFmpeg is a critical dependency for Auriel AI's video processing capabilities. This guide provides platform-specific installation instructions.

## Table of Contents
- [macOS Installation](#macos-installation)
- [Windows Installation](#windows-installation)
- [Linux Installation](#linux-installation)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## macOS Installation

### Method 1: Using Homebrew (Recommended)

1. **Install Homebrew** (if not already installed):
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

2. **Install FFmpeg**:
```bash
brew install ffmpeg
```

3. **Install with additional codecs** (optional):
```bash
brew install ffmpeg --with-libvpx --with-libvorbis --with-libopus
```

### Method 2: Manual Installation

1. Download the latest static build from: https://evermeet.cx/ffmpeg/
2. Extract the downloaded archive
3. Move the `ffmpeg` binary to `/usr/local/bin/`:
```bash
sudo mv ffmpeg /usr/local/bin/
sudo chmod +x /usr/local/bin/ffmpeg
```

## Windows Installation

### Method 1: Using Chocolatey

1. **Install Chocolatey** (run as Administrator):
```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
```

2. **Install FFmpeg**:
```powershell
choco install ffmpeg
```

### Method 2: Manual Installation

1. Download the latest build from: https://www.gyan.dev/ffmpeg/builds/
   - Choose "release builds" → "full"
   
2. Extract the archive to `C:\ffmpeg`

3. Add FFmpeg to PATH:
   - Open System Properties → Advanced → Environment Variables
   - Under System Variables, find and edit "Path"
   - Add `C:\ffmpeg\bin`
   - Click OK to save

4. Restart your command prompt or PowerShell

### Method 3: Using Scoop

1. **Install Scoop**:
```powershell
iwr -useb get.scoop.sh | iex
```

2. **Install FFmpeg**:
```powershell
scoop install ffmpeg
```

## Linux Installation

### Ubuntu/Debian

```bash
sudo apt update
sudo apt install ffmpeg
```

### Fedora/CentOS/RHEL

```bash
# Enable RPM Fusion repository first
sudo dnf install https://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
sudo dnf install ffmpeg
```

### Arch Linux

```bash
sudo pacman -S ffmpeg
```

### From Source (Advanced)

1. **Install dependencies**:
```bash
# Ubuntu/Debian
sudo apt-get install build-essential yasm cmake libtool libc6 libc6-dev unzip wget

# CentOS/RHEL
sudo yum install gcc gcc-c++ make cmake git wget
```

2. **Download and compile**:
```bash
wget https://ffmpeg.org/releases/ffmpeg-snapshot.tar.bz2
tar xjf ffmpeg-snapshot.tar.bz2
cd ffmpeg
./configure --enable-gpl --enable-version3 --enable-shared
make
sudo make install
```

## Verification

After installation, verify FFmpeg is working:

```bash
ffmpeg -version
```

You should see output similar to:
```
ffmpeg version 6.0 Copyright (c) 2000-2023 the FFmpeg developers
built with Apple clang version 14.0.3 (clang-1403.0.22.14.1)
configuration: --enable-gpl --enable-version3 ...
```

### Test Basic Functionality

```bash
# Create a test video
ffmpeg -f lavfi -i testsrc=duration=10:size=320x240:rate=30 test.mp4

# Get video information
ffmpeg -i test.mp4
```

## Troubleshooting

### Common Issues

#### 1. "ffmpeg: command not found"
- **Solution**: FFmpeg is not in your PATH. Follow the installation steps again and ensure the binary location is added to PATH.

#### 2. Permission Denied
- **macOS/Linux**: Use `sudo` for installation commands
- **Windows**: Run as Administrator

#### 3. Outdated Version
- **macOS**: `brew upgrade ffmpeg`
- **Windows**: `choco upgrade ffmpeg` or reinstall manually
- **Linux**: Update through your package manager

#### 4. Missing Codecs
Some codecs may require additional installation:
- **H.264**: Usually included
- **H.265/HEVC**: May require `libx265`
- **VP9**: May require `libvpx`

### Platform-Specific Issues

#### macOS Apple Silicon (M1/M2/M3)
- Ensure you have the ARM64 version of FFmpeg
- Homebrew automatically installs the correct version

#### Windows Path Issues
- Use forward slashes or escaped backslashes in paths
- Wrap paths with spaces in quotes

#### Linux Permission Issues
- May need to run with `sudo` for system-wide installation
- Check SELinux policies if applicable

## Auriel AI Integration

Once installed, Auriel AI will automatically detect FFmpeg. You can verify detection by running:

```bash
python main.py
```

The system information output will indicate if FFmpeg is available.

## Additional Resources

- [FFmpeg Official Documentation](https://ffmpeg.org/documentation.html)
- [FFmpeg Wiki](https://trac.ffmpeg.org/wiki)
- [Auriel AI Video Processing Guide](./video-processing.md)