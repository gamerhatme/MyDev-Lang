import { ChildProcess, spawn } from "child_process";
import * as net from "net";
import * as path from "path";

export type RenderBackend = "are2.0-vulkan" | "virgl" | "software-are1.3";

export interface MyDevRuntimeConfig {
  backend: RenderBackend;
  sysmiiSandbox: boolean;
  miira1nSandbox: boolean;
  blockGpuSpawns: boolean;
}

export interface SpawnTask {
  name: string;
  requiresGpu: boolean;
  cmd: string;
  args: string[];
  env?: NodeJS.ProcessEnv;
}

const DORISD_SOCK = "/tmp/dorisd.sock";

export class OrpipedSupervisor {
  private processes = new Map<string, ChildProcess>();
  private config: MyDevRuntimeConfig;
  private rootDir: string;

  constructor(config: MyDevRuntimeConfig) {
    this.config = config;
    this.rootDir = path.resolve(__dirname, "..");
  }

  public spawnTask(task: SpawnTask): ChildProcess | null {
    if (this.config.blockGpuSpawns && task.requiresGpu) {
      console.warn(`[are1.3 -> orpiped] Blocked GPU process spawn: ${task.name}`);
      return null;
    }

    console.log(`[orpiped] Spawning daemon: ${task.name}`);
    const child = spawn(task.cmd, task.args, {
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

  public sendDorisdCmd(cmd: string, extra: Record<string, unknown> = {}): Promise<any> {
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
        } catch (err) {
          reject(err);
        }
      });
      client.on("error", reject);
    });
  }

  public bootCoreDaemons(): void {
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
    } else {
      console.log("[orpiped] Skipping sysmii DRI3 worker (sandbox flags disabled or are1.3 active)");
    }

    // 3. Run initial sysra1n health audit once dorisd socket comes online
    setTimeout(async () => {
      try {
        const audit = await this.sendDorisdCmd("sysra1n.audit");
        console.log("[orpiped -> sysra1n]", JSON.stringify(audit));
      } catch (err) {
        console.warn("[orpiped] dorisd socket check skipped:", (err as Error).message);
      }
    }, 600);
  }

  public shutdownAll(): void {
    for (const [name, proc] of this.processes.entries()) {
      console.log(`[orpiped] Stopping ${name}...`);
      proc.kill("SIGTERM");
    }
    this.processes.clear();
  }
}
