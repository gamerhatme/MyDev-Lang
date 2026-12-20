"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
const electron_1 = require("electron");
const path = __importStar(require("path"));
const orpiped_1 = require("./orpiped");
function parseRuntimeConfig(argv) {
    const isSoftwareAre13 = argv.includes("--enable-software-are1.3");
    const isDisableAre2 = argv.includes("--disable-are2.0");
    let backend = "are2.0-vulkan";
    if (isSoftwareAre13) {
        backend = "software-are1.3";
    }
    else if (isDisableAre2) {
        backend = "virgl";
    }
    return {
        backend,
        sysmiiSandbox: !isSoftwareAre13 && !argv.includes("--disable-sysmii-process-sandbox"),
        miira1nSandbox: !isSoftwareAre13 && !argv.includes("--disable-miira1n-are2.0-sandbox"),
        blockGpuSpawns: isSoftwareAre13,
    };
}
const runtimeConfig = parseRuntimeConfig(process.argv);
// Configure Asparagus Rendering Engine (Electron 45.5.0 Chromium switches) BEFORE app.whenReady()
if (runtimeConfig.backend === "software-are1.3") {
    process.env.LIBGL_ALWAYS_SOFTWARE = "1";
    process.env.GALLIUM_DRIVER = process.argv.includes("--use-softpipe") ? "softpipe" : "llvmpipe";
    electron_1.app.disableHardwareAcceleration();
    electron_1.app.commandLine.appendSwitch("disable-gpu");
    electron_1.app.commandLine.appendSwitch("disable-gpu-compositing");
}
else if (runtimeConfig.backend === "virgl") {
    electron_1.app.commandLine.appendSwitch("use-gl", "angle");
    electron_1.app.commandLine.appendSwitch("use-angle", "gl");
}
else {
    // Native Vulkan are2.0 mode
    electron_1.app.commandLine.appendSwitch("enable-vulkan");
    electron_1.app.commandLine.appendSwitch("use-vulkan");
}
if (!runtimeConfig.sysmiiSandbox || !runtimeConfig.miira1nSandbox) {
    electron_1.app.commandLine.appendSwitch("no-sandbox");
    electron_1.app.commandLine.appendSwitch("no-zygote");
}
const orpiped = new orpiped_1.OrpipedSupervisor(runtimeConfig);
function createMainWindow() {
    const win = new electron_1.BrowserWindow({
        width: 880,
        height: 560,
        transparent: true,
        frame: false,
        webPreferences: {
            preload: path.join(__dirname, "preload.js"),
            contextIsolation: true,
            nodeIntegration: false,
        },
    });
    win.loadFile(path.join(__dirname, "..", "ui", "index.html"));
}
electron_1.app.whenReady().then(() => {
    console.log(`[Asparagus Rendering Engine] Booting in ${runtimeConfig.backend} mode`);
    orpiped.bootCoreDaemons();
    electron_1.ipcMain.handle("get-runtime-config", () => runtimeConfig);
    electron_1.ipcMain.handle("dorisd-cmd", (_event, cmd, extra = {}) => orpiped.sendDorisdCmd(cmd, extra));
    createMainWindow();
});
electron_1.app.on("window-all-closed", () => {
    orpiped.shutdownAll();
    electron_1.app.quit();
});
