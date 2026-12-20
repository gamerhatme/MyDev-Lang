const { app, BrowserWindow, ipcMain } = require('electron');
const fs = require('fs');
const path = require('path');

// Termux PRoot & Turnip + Zink GPU acceleration switches
app.commandLine.appendSwitch('no-sandbox');
app.commandLine.appendSwitch('disable-dev-shm-usage');
app.commandLine.appendSwitch('ignore-gpu-blocklist');

// Optional CLI argument: --script /path/to/compiled.js (for `mydev run`)
const scriptArgIndex = process.argv.indexOf('--script');
const targetScript = scriptArgIndex !== -1 ? process.argv[scriptArgIndex + 1] : null;

function createWindow() {
  const win = new BrowserWindow({
    width: 960,
    height: 600,
    title: 'Asparagus Rendering Engine',
    backgroundColor: '#0b0e14',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  win.setMenuBarVisibility(false);
  win.loadFile('index.html');

  // IPC Handlers for Asparagus Engine calls
  ipcMain.on('asparagus:set-title', (_event, title) => {
    win.setTitle(String(title));
  });

  ipcMain.on('asparagus:resize', (_event, { width, height }) => {
    win.setSize(Math.round(width), Math.round(height));
  });

  ipcMain.on('asparagus:quit', () => {
    app.quit();
  });

  ipcMain.handle('asparagus:read-file', (_event, filePath) => {
    return fs.readFileSync(path.resolve(filePath), 'utf8');
  });

  ipcMain.handle('asparagus:get-entry-script', () => {
    if (targetScript && fs.existsSync(targetScript)) {
      return fs.readFileSync(targetScript, 'utf8');
    }
    const defaultApp = path.join(__dirname, 'app.js');
    if (fs.existsSync(defaultApp)) {
      return fs.readFileSync(defaultApp, 'utf8');
    }
    return null;
  });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => app.quit());
