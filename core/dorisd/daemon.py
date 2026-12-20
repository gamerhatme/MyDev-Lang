import json
import logging
import os
import signal
import socket
from pathlib import Path
from glycosys.engine import GlycosysEngine
from core.sysra1n.audit import run_sysra1n_audit

logging.basicConfig(level=logging.INFO, format="[dorisd] %(levelname)s: %(message)s")
log = logging.getLogger("dorisd")

SOCK_PATH = Path("/tmp/dorisd.sock")

class DorisDaemon:
    def __init__(self, mods_dir: Path, proot_rootfs: Path | None = None) -> None:
        self.running = True
        self.glycosys = GlycosysEngine(mods_dir=mods_dir, proot_rootfs=proot_rootfs)

    def handle_request(self, req: dict) -> dict:
        cmd = req.get("cmd", "")
        if cmd == "ping":
            return {"ok": True, "pid": os.getpid(), "ppid": os.getppid()}
        if cmd == "mod.list":
            return {"ok": True, "loaded": self.glycosys.loaded}
        if cmd == "mod.reload":
            loaded = self.glycosys.load_all()
            return {"ok": True, "reloaded": loaded}
        if cmd == "mod.emit":
            event = req.get("event", "on_command")
            payload = req.get("payload", {})
            results = self.glycosys.emit(event, **payload)
            return {"ok": True, "event": event, "results": results}
        if cmd == "sysra1n.audit":
            return {"ok": True, "audit": run_sysra1n_audit(self.glycosys, SOCK_PATH)}
        return {"ok": False, "error": f"Unknown command: {cmd}"}

    def serve(self) -> None:
        if SOCK_PATH.exists():
            SOCK_PATH.unlink()

        self.glycosys.load_all()
        self.glycosys.emit("on_boot", pid1="orpiped", daemon="dorisd")

        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(SOCK_PATH))
        server.listen(16)
        server.settimeout(1.0)
        log.info("Listening on %s (Glycosys loaded: %s)", SOCK_PATH, self.glycosys.loaded)

        def _stop(signum, _frame):
            log.info("Signal %s received, shutting down dorisd...", signum)
            self.running = False

        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)

        try:
            while self.running:
                try:
                    conn, _ = server.accept()
                except TimeoutError:
                    continue
                with conn:
                    raw = conn.recv(65536).decode("utf-8").strip()
                    if not raw:
                        continue
                    try:
                        resp = self.handle_request(json.loads(raw))
                    except Exception as exc:
                        resp = {"ok": False, "error": str(exc)}
                    conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
        finally:
            self.glycosys.emit("on_shutdown", reason="dorisd_stop")
            server.close()
            if SOCK_PATH.exists():
                SOCK_PATH.unlink()
            log.info("dorisd stopped cleanly.")

if __name__ == "__main__":
    DorisDaemon(Path("glycosys/mods")).serve()

