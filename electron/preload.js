const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('AsparagusHost', {
  setTitle: (title) => ipcRenderer.send('asparagus:set-title', title),
  resizeWindow: (width, height) => ipcRenderer.send('asparagus:resize', { width, height }),
  quit: () => ipcRenderer.send('asparagus:quit'),
  readFile: (filePath) => ipcRenderer.invoke('asparagus:read-file', filePath),
  getEntryScript: () => ipcRenderer.invoke('asparagus:get-entry-script'),
  sys: {
    platform: process.platform,
    arch: process.arch
  }
});
