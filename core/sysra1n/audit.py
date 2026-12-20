import os
from pathlib import Path
from glycosys.engine import GlycosysEngine
from glycosys.manifest import ALLOWED_PERMISSIONS

def run_sysra1n_audit(engine: GlycosysEngine, sock_path: Path) -> dict:
    report = {
        "supervisor": "orpiped.ts",
        "render_backend": os.environ.get("MYDEV_BACKEND", "standalone"),
        "sandboxes": {
            "sysmii": os.environ.get("MYDEV_SYSMII_SANDBOX", "false") == "true",
            "miira1n": os.environ.get("MYDEV_MIIRA1N_SANDBOX", "false") == "true",
            "block_gpu_spawns": os.environ.get("MYDEV_BLOCK_GPU_SPAWNS", "false") == "true",
        },
        "dorisd_socket_ready": sock_path.exists(),
        "mods_discovered": len(engine.manifests),
        "mods_loaded": list(engine.loaded),
        "issues": [],
    }

    for mod_id, manifest in engine.manifests.items():
        entry_file = manifest.mod_dir / manifest.entry
        if not entry_file.is_file():
            report["issues"].append(f"[{mod_id}] Missing entrypoint: {manifest.entry}")

        bad_perms = set(manifest.permissions) - ALLOWED_PERMISSIONS
        if bad_perms:
            report["issues"].append(f"[{mod_id}] Unauthorized permissions: {sorted(bad_perms)}")

        if not manifest.isolated and "sysra1n_diag" not in manifest.permissions:
            report["issues"].append(f"[{mod_id}] Unisolated mod running without explicit privilege review")

    report["status"] = "healthy" if not report["issues"] else "degraded"
    return report
