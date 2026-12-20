import { contextBridge, ipcRenderer } from "electron";

contextBridge.exposeInMainWorld("mydev", {
  getRuntimeConfig: () => ipcRenderer.invoke("get-runtime-config"),
  listMods: () => ipcRenderer.invoke("dorisd-cmd", "mod.list"),
  reloadMods: () => ipcRenderer.invoke("dorisd-cmd", "mod.reload"),
  emitEvent: (event: string, payload: Record<string, unknown> = {}) =>
    ipcRenderer.invoke("dorisd-cmd", "mod.emit", { event, payload }),
  runAudit: () => ipcRenderer.invoke("dorisd-cmd", "sysra1n.audit"),
});
