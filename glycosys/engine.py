import importlib.util
import logging
from pathlib import Path
from typing import Any
from .hooks import HookBus
from .manifest import ModManifest
from .sandbox_exec import SandboxRunner

log = logging.getLogger("glycosys.engine")

class GlycosysEngine:
    def __init__(self, mods_dir: Path, proot_rootfs: Path | None = None) -> None:
        self.mods_dir = mods_dir
        self.hooks = HookBus()
        self.sandbox = SandboxRunner(proot_rootfs=proot_rootfs)
        self.manifests: dict[str, ModManifest] = {}
        self.loaded: list[str] = []

    def discover(self) -> None:
        self.manifests.clear()
        if not self.mods_dir.exists():
            return
        for manifest_path in sorted(self.mods_dir.glob("*/mod.json")):
            manifest = ModManifest.from_file(manifest_path)
            self.manifests[manifest.id] = manifest

    def _resolve_load_order(self) -> list[ModManifest]:
        visited: set[str] = set()
        visiting: set[str] = set()
        order: list[ModManifest] = []

        def visit(mod_id: str) -> None:
            if mod_id in visited:
                return
            if mod_id in visiting:
                raise RuntimeError(f"Circular mod dependency involving '{mod_id}'")
            if mod_id not in self.manifests:
                raise RuntimeError(f"Missing required dependency '{mod_id}'")
            visiting.add(mod_id)
            for dep in self.manifests[mod_id].requires:
                visit(dep)
            visiting.remove(mod_id)
            visited.add(mod_id)
            order.append(self.manifests[mod_id])

        for mid in self.manifests:
            visit(mid)
        return order

    def load_all(self) -> list[str]:
        self.discover()
        self.loaded.clear()
        self.hooks._handlers.clear()
        for manifest in self._resolve_load_order():
            if manifest.isolated:
                self._bind_sandboxed_mod(manifest)
            else:
                self._load_trusted_mod(manifest)
            self.loaded.append(manifest.id)
            log.info("Loaded mod: %s v%s (isolated=%s)", manifest.id, manifest.version, manifest.isolated)
        return self.loaded

    def _bind_sandboxed_mod(self, manifest: ModManifest) -> None:
        def forwarder(**payload: Any) -> Any:
            event_name = payload.pop("_event", "on_event")
            return self.sandbox.run_event(manifest, event_name, payload)

        for hook_name in ("on_boot", "on_command", "on_shutdown"):
            self.hooks.register(
                hook_name,
                manifest.id,
                lambda _ev=hook_name, **kw: forwarder(_event=_ev, **kw),
            )

    def _load_trusted_mod(self, manifest: ModManifest) -> None:
        entry_path = manifest.mod_dir / manifest.entry
        spec = importlib.util.spec_from_file_location(f"glycosys_mod_{manifest.id}", entry_path)
        if not spec or not spec.loader:
            raise ImportError(f"Cannot load trusted mod '{manifest.id}'")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if hasattr(module, "setup"):
            module.setup(self)

    def emit(self, event: str, **payload: Any) -> list[Any]:
        return self.hooks.emit(event, **payload)

