from dataclasses import dataclass, field
from pathlib import Path
import json

ALLOWED_PERMISSIONS = {"ipc", "fs_read", "fs_write", "sandbox_spawn", "sysra1n_diag"}

@dataclass
class ModManifest:
    id: str
    name: str
    version: str
    entry: str = "entry.py"
    isolated: bool = True
    requires: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    mod_dir: Path = Path(".")

    @classmethod
    def from_file(cls, manifest_path: Path) -> "ModManifest":
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        for key in ("id", "name", "version"):
            if key not in data or not isinstance(data[key], str):
                raise ValueError(f"Invalid or missing '{key}' in {manifest_path}")

        perms = data.get("permissions", [])
        unknown = set(perms) - ALLOWED_PERMISSIONS
        if unknown:
            raise PermissionError(f"Mod '{data['id']}' requested unknown permissions: {unknown}")

        return cls(
            id=data["id"],
            name=data["name"],
            version=data["version"],
            entry=data.get("entry", "entry.py"),
            isolated=bool(data.get("isolated", True)),
            requires=list(data.get("requires", [])),
            permissions=list(perms),
            mod_dir=manifest_path.parent,
        )

