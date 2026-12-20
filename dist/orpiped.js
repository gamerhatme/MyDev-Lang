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
exports.OrpipedSupervisor = void 0;
const child_process_1 = require("child_process");
const net = __importStar(require("net"));
const path = __importStar(require("path"));
const DORISD_SOCK = "/tmp/dorisd.sock";
class OrpipedSupervisor {
    processes = new Map();
    config;
    rootDir;
    constructor(config) {
        this.config = config;
        this.rootDir = path.resolve(__dirname, "..");
    }
    spawnTask(task) {
        if (this.config.blockGpuSpawns && task.requiresGpu) {
            console.warn(`[are1.3 -> orpiped] Blocked GPU process spawn: ${task.name}`);
            return null;
        }
        console.log(`[orpiped] Spawning daemon: ${task.name}`);
        const child = (0, child_process_1.spawn)(task.cmd, task.args, {
            cwd: this.rootDir,
            stdio: ["pipe", "pipe", "pipe"],
            env: { ...process.env, ...task.env },
        });
        child.stdout?.on("data", (data) => {
            console.log(`[${task.name}] ${data.toString().trim()}`);
        });
        child.stderr?.on("data", (data) => {
            console.error(`[${task.name}:err] ${data.toString().trim()}`);
        });
        child.on("exit", (code) => {
            console.log(`[orpiped] Daemon ${task.name} exited with code ${code}`);
            this.processes.delete(task.name);
        });
        this.processes.set(task.name, child);
        return child;
    }
    sendDorisdCmd(cmd, extra = {}) {
        return new Promise((resolve, reject) => {
            const client = net.createConnection(DORISD_SOCK, () => {
                client.write(JSON.stringify({ cmd, ...extra }) + "\n");
            });
            let buf = "";
            client.on("data", (chunk) => {
                buf += chunk.toString("utf-8");
            });
            client.on("end", () => {
                try {
                    resolve(JSON.parse(buf.trim()));
                }
                catch (err) {
                    reject(err);
                }
            });
            client.on("error", reject);
        });
    }
    bootCoreDaemons() {
        // 1. Spawn dorisd + Glycosys mod engine (CPU/user-space safe)
        const dorisdPath = path.join(this.rootDir, "daemons", "dorisd.py");
        this.spawnTask({
            name: "dorisd",
            requiresGpu: false,
            cmd: "python3",
            args: [dorisdPath],
            env: {
                PYTHONPATH: `${this.rootDir}:${path.join(this.rootDir, "sdk")}`,
                MYDEV_BACKEND: this.config.backend,
                MYDEV_SYSMII_SANDBOX: String(this.config.sysmiiSandbox),
                MYDEV_MIIRA1N_SANDBOX: String(this.config.miira1nSandbox),
                MYDEV_BLOCK_GPU_SPAWNS: String(this.config.blockGpuSpawns),
            },
        });
        // 2. Spawn sysmii GPU worker only when sandboxes are enabled and are1.3 isn't blocking GPU spawns
        if (this.config.sysmiiSandbox && this.config.miira1nSandbox) {
            this.spawnTask({
                name: "sysmii-dri3-worker",
                requiresGpu: true,
                cmd: "echo",
                args: ["sysmii DRI3 surface worker active"],
            });
        }
        else {
            console.log("[orpiped] Skipping sysmii DRI3 worker (sandbox flags disabled or are1.3 active)");
        }
        // 3. Run initial sysra1n health audit once dorisd socket comes online
        setTimeout(async () => {
            try {
                const audit = await this.sendDorisdCmd("sysra1n.audit");
                console.log("[orpiped -> sysra1n]", JSON.stringify(audit));
            }
            catch (err) {
                console.warn("[orpiped] dorisd socket check skipped:", err.message);
            }
        }, 600);
    }
    shutdownAll() {
        for (const [name, proc] of this.processes.entries()) {
            console.log(`[orpiped] Stopping ${name}...`);
            proc.kill("SIGTERM");
        }
        this.processes.clear();
    }
}
exports.OrpipedSupervisor = OrpipedSupervisor;
