import { app, BrowserWindow, ipcMain } from "electron";
import * as path from "path";
import { MyDevRuntimeConfig, OrpipedSupervisor, RenderBackend } from "./orpiped";

function parseRuntimeConfig(argv: string[]): MyDevRuntimeConfig {
  const isSoftwareAre13 = argv.includes("--enable-software-are1.3");
  const isDisableAre2 = argv.includes("--disable-are2.0");

  let backend: RenderBackend = "are2.0-vulkan";
  if (isSoftwareAre13) {
    backend = "software-are1.3";
  } else if (isDisableAre2) {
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
  app.disableHardwareAcceleration();
  app.commandLine.appendSwitch("disable-gpu");
  app.commandLine.appendSwitch("disable-gpu-compositing");
} else if (runtimeConfig.backend === "virgl") {
  app.commandLine.appendSwitch("use-gl", "angle");
  app.commandLine.appendSwitch("use-angle", "gl");
} else {
  // Native Vulkan are2.0 mode
  app.commandLine.appendSwitch("enable-vulkan");
  app.commandLine.appendSwitch("use-vulkan");
}

if (!runtimeConfig.sysmiiSandbox || !runtimeConfig.miira1nSandbox) {
  app.commandLine.appendSwitch("no-sandbox");
  app.commandLine.appendSwitch("no-zygote");
}

const orpiped = new OrpipedSupervisor(runtimeConfig);

function createMainWindow(): void {
  const win = new BrowserWindow({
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

app.whenReady().then(() => {
  console.log(`[Asparagus Rendering Engine] Booting in ${runtimeConfig.backend} mode`);
  orpiped.bootCoreDaemons();

  ipcMain.handle("get-runtime-config", () => runtimeConfig);
  ipcMain.handle("dorisd-cmd", (_event, cmd: string, extra: Record<string, unknown> = {}) =>
    orpiped.sendDorisdCmd(cmd, extra)
  );

  createMainWindow();
});

app.on("window-all-closed", () => {
  orpiped.shutdownAll();
  app.quit();
});
