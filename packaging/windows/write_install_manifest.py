"""Write the per-build install manifest used for updates and uninstall safety."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print("usage: write_install_manifest.py <bundle_dir> [manifest_path]")
        return 2
    bundle = Path(sys.argv[1]).resolve()
    manifest_path = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else bundle / "install_manifest.json"
    files = []
    for path in sorted(bundle.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle).as_posix()
        if rel == manifest_path.relative_to(bundle).as_posix():
            continue
        if "__pycache__" in path.parts or path.suffix.lower() in (".pyc", ".pyo", ".pdb"):
            continue
        files.append({
            "path": rel,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    payload = {
        "schema": "frreact.install_manifest/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "file_count": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "files": files,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("wrote %s (%d files, %.1f MiB)" % (
        manifest_path, payload["file_count"], payload["total_bytes"] / (1024 * 1024)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
