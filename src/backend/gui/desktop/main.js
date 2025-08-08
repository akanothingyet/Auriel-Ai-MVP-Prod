const { app, BrowserWindow, Menu, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let flaskProcess;

// Start the Flask server
function startFlaskServer() {
    // Use the integrated version with AI components
    const script = path.join(__dirname, '..', '..', '..', 'src', 'gui', 'app_integrated.py');
    
    // Use python or python3 depending on the system
    const pythonCommand = process.platform === 'win32' ? 'python' : 'python3';
    
    flaskProcess = spawn(pythonCommand, [script], {
        cwd: path.join(__dirname, '..', '..', '..'),
        env: {...process.env, FLASK_RUN_HOST: '127.0.0.1'}
    });
    
    flaskProcess.stdout.on('data', (data) => {
        console.log(`Flask: ${data}`);
    });
    
    flaskProcess.stderr.on('data', (data) => {
        console.error(`Flask Error: ${data}`);
    });
}

// Create the application window
function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1400,
        height: 900,
        title: 'Auriel AI - Intelligent Viral Creation Engine',
        icon: path.join(__dirname, 'assets', 'icon.png'),
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            webSecurity: true
        }
    });

    // Create application menu
    const menu = Menu.buildFromTemplate([
        {
            label: 'File',
            submenu: [
                {
                    label: 'Upload Video',
                    accelerator: 'CmdOrCtrl+O',
                    click: () => {
                        mainWindow.webContents.executeJavaScript('document.getElementById("fileInput").click()');
                    }
                },
                { type: 'separator' },
                {
                    label: 'Quit',
                    accelerator: process.platform === 'darwin' ? 'Cmd+Q' : 'Ctrl+Q',
                    click: () => {
                        app.quit();
                    }
                }
            ]
        },
        {
            label: 'View',
            submenu: [
                { role: 'reload' },
                { role: 'forceReload' },
                { role: 'toggleDevTools' },
                { type: 'separator' },
                { role: 'resetZoom' },
                { role: 'zoomIn' },
                { role: 'zoomOut' },
                { type: 'separator' },
                { role: 'togglefullscreen' }
            ]
        },
        {
            label: 'Help',
            submenu: [
                {
                    label: 'About Auriel AI',
                    click: () => {
                        dialog.showMessageBox(mainWindow, {
                            type: 'info',
                            title: 'About Auriel AI',
                            message: 'Auriel AI - Intelligent Viral Creation Engine',
                            detail: 'Version 1.0.0\n\nAn AI-powered video processing tool that learns and adapts to create increasingly effective viral clips.',
                            buttons: ['OK']
                        });
                    }
                }
            ]
        }
    ]);
    
    Menu.setApplicationMenu(menu);

    // Wait a bit for Flask to start, then load the URL
    setTimeout(() => {
        mainWindow.loadURL('http://localhost:5000');
    }, 2000);

    // Handle window closed
    mainWindow.on('closed', () => {
        mainWindow = null;
    });
}

// App event handlers
app.whenReady().then(() => {
    startFlaskServer();
    createWindow();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
        app.quit();
    }
});

app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
        createWindow();
    }
});

app.on('before-quit', () => {
    // Kill Flask process when app quits
    if (flaskProcess) {
        flaskProcess.kill();
    }
});