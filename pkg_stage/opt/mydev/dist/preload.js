"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const electron_1 = require("electron");
electron_1.contextBridge.exposeInMainWorld("mydev", {
    getRuntimeConfig: () => electron_1.ipcRenderer.invoke("get-runtime-config"),
    listMods: () => electron_1.ipcRenderer.invoke("dorisd-cmd", "mod.list"),
    reloadMods: () => electron_1.ipcRenderer.invoke("dorisd-cmd", "mod.reload"),
    emitEvent: (event, payload = {}) => electron_1.ipcRenderer.invoke("dorisd-cmd", "mod.emit", { event, payload }),
    runAudit: () => electron_1.ipcRenderer.invoke("dorisd-cmd", "sysra1n.audit"),
});
