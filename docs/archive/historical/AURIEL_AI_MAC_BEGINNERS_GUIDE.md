# 🍎 Auriel AI Docker Setup - Mac Beginner's Guide

## 🎯 What You're Installing
You're setting up the infrastructure (database, caching, monitoring) for the Auriel AI video processing application. Think of it like installing the foundation and plumbing before building a house.

---

## 📱 Step 1: Install Docker Desktop (5 minutes)

1. **Open Safari** and go to:
   ```
   docker.com
   ```

2. Click the big blue **"Download for Mac"** button

3. **Check your Mac type**:
   - Click the Apple  menu (top-left)
   - Click "About This Mac"
   - Look for "Chip" or "Processor"
   - If it says "Apple M1/M2/M3" → Download "Apple Silicon"
   - If it says "Intel" → Download "Intel Chip"

4. **Install Docker**:
   - Open your Downloads folder
   - Double-click "Docker.dmg"
   - Drag Docker icon to Applications folder
   - Open Applications folder
   - Double-click Docker
   - Click "Open" when security prompt appears
   - Follow the setup wizard

5. **You'll know it's working when**:
   - You see a whale icon in your menu bar (top-right)
   - The whale is not moving/animated

---

## 💻 Step 2: Open Terminal (1 minute)

**Method 1: Spotlight**
- Press `Command + Space`
- Type: terminal
- Press Enter

**Method 2: Finder**
- Open Finder
- Go to Applications → Utilities
- Double-click Terminal

**Terminal Tips:**
- It's a black/white window where you type commands
- Each command is typed then Enter to run
- Copy/paste works with Cmd+C and Cmd+V

---

## 📦 Step 3: Get the Package Ready (2 minutes)

1. **In Terminal, type these commands** (press Enter after each):
   ```
   cd ~/Downloads
   ```
   (This goes to your Downloads folder)

2. **Extract the package**:
   ```
   unzip auriel-ai-docker-package-mac-complete.zip
   ```

3. **Go into the folder**:
   ```
   cd auriel-ai-docker-package-mac
   ```

4. **Make scripts runnable**:
   ```
   chmod +x *.sh
   ```

---

## 🚀 Step 4: Run the Magic Setup (10-15 minutes)

1. **Start the setup**:
   ```
   ./setup-docker.sh
   ```

2. **What will happen**:
   - ✅ "Docker is installed" message
   - 📝 A text editor opens with configuration
   - ⏳ Downloads necessary files
   - 🚀 Starts all services

3. **When the editor opens**, you need to change these lines:
   
   Find these lines and replace the values after the = sign:
   ```
   POSTGRES_PASSWORD=ChooseAStrongPassword123!
   REDIS_PASSWORD=AnotherStrongPassword456!
   ADMIN_EMAIL=your-actual-email@gmail.com
   ADMIN_PASSWORD=YourAdminLogin789!
   GRAFANA_ADMIN_PASSWORD=GrafanaPassword321!
   ```
   
   **Important**: 
   - Use different passwords for each
   - Include numbers and symbols
   - Write them down somewhere safe!

4. **Save the file**:
   - Press `Cmd + S`
   - Close the editor window
   - Go back to Terminal
   - Press Enter to continue

5. **Choose deployment type**:
   - When asked, type: `1`
   - Press Enter
   - Wait while it downloads everything

---

## ✅ Step 5: Check Everything Works (2 minutes)

1. **Open Safari** and try these links:
   
   | What | Link | What You Should See |
   |------|------|---------------------|
   | Database Admin | http://localhost:8055 | Login page |
   | Monitoring | http://localhost:3001 | Grafana login |
   | Metrics | http://localhost:9090 | Prometheus page |

2. **In Terminal**, check services:
   ```
   docker ps
   ```
   You should see a list of running services

---

## 🎯 Daily Use

**Start Everything** (each day):
```
cd ~/Downloads/auriel-ai-docker-package-mac
./quick-start.sh
```

**Stop Everything** (when done):
```
cd ~/Downloads/auriel-ai-docker-package-mac
./stop-all.sh
```

---

## 🚨 If Something Goes Wrong

1. **Run the doctor**:
   ```
   ./troubleshoot.sh
   ```

2. **Common Fixes**:
   
   **"Cannot connect to Docker"**
   - Make sure Docker Desktop is running (whale in menu bar)
   
   **"Port already in use"**
   - Another program is using that port
   - Try restarting your Mac
   
   **"Permission denied"**
   - Run: `chmod +x *.sh`
   - Try again

3. **Nuclear Option** (start over):
   ```
   ./cleanup.sh
   ```
   Then run setup again

---

## 📝 What to Tell Your Friend If You Need Help

"I ran the setup script and got this error: [copy the error message]"

Include:
1. Screenshot of Terminal
2. What step you were on
3. Any error messages

---

## 🎉 Success Looks Like

- ✅ No error messages in Terminal
- ✅ The command `docker ps` shows ~15 running containers
- ✅ You can open http://localhost:8055 in Safari
- ✅ The troubleshoot script shows mostly green checkmarks

---

## 💡 Pro Tips

1. **Keep Terminal Open** - You'll need it running
2. **Save Your Passwords** - Write them down!
3. **Don't Panic** - Errors are normal, they can be fixed
4. **Take Screenshots** - If you need help

---

Remember: You're just setting up the infrastructure. The actual Auriel AI application needs to be run separately after this is working!

Good luck! You've got this! 🚀