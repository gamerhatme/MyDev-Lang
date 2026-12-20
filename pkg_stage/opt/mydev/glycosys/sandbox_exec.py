from pathlib import Path
import json
import resource
import subprocess
import sys
from .manifest import ModManifest

INTERPRETER_PATH = Path(__file__).resolve().parents[1] / "core" / "lang" / "interpreter.py"

def _apply_sandbox_limits(cpu_sec: int = 5, mem_mb: int = 128) -> None:
    mem_bytes = mem_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_sec, cpu_sec))
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024 * 1024, 10 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))

class SandboxRunner:
    def __init__(self, proot_rootfs: Path | None = None, state_root: Path = Path("/tmp/mydev_sandboxes")) -> None:
        self.proot_rootfs = proot_rootfs
        self.state_root = state_root
        self.state_root.mkdir(parents=True, exist_ok=True)

    def run_event(self, manifest: ModManifest, event: str, payload: dict) -> dict:
        entry_file = (manifest.mod_dir / manifest.entry).resolve()
        if not entry_file.is_file():
            raise FileNotFoundError(f"Entrypoint missing: {entry_file}")

        mod_scratch = self.state_root / manifest.id
        mod_scratch.mkdir(parents=True, exist_ok=True)

        clean_env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HOME": str(mod_scratch),
            "MYDEV_MOD_ID": manifest.id,
            "MYDEV_MOD_PERMS": ",".join(manifest.permissions),
            "MYDEV_EVENT": event,
            "MYDEV_PAYLOAD": json.dumps(payload),
        }

        if entry_file.suffix == ".mydev":
            cmd = [sys.executable, "-I", str(INTERPRETER_PATH), str(entry_file)]
        else:
            cmd = [sys.executable, "-I", str(entry_file)]

        if self.proot_rootfs and self.proot_rootfs.exists():
            cmd = [
                "proot",
                "-r", str(self.proot_rootfs),
                "-b", f"{manifest.mod_dir}:/mod:ro",
                "-b", f"{mod_scratch}:/scratch:rw",
                "-w", "/scratch",
                *cmd,
            ]

        proc = subprocess.run(
            cmd,
            cwd=str(mod_scratch),
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=10,
            preexec_fn=_apply_sandbox_limits,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Sandboxed mod '{manifest.id}' exited {proc.returncode}: {proc.stderr.strip()}")

        out = proc.stdout.strip()
        return json.loads(out) if out.startswith("{") else {"output": out}
