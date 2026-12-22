"""Collect installed-distribution license files and component metadata."""
from __future__ import annotations

import importlib.metadata as md
import json
import os
import shutil
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: collect_licenses.py <bundle_dir>")
        return 2
    bundle = Path(sys.argv[1]).resolve()
    target = bundle / "licenses"
    target.mkdir(parents=True, exist_ok=True)
    build_only = {
        "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile",
        "pywin32-ctypes", "setuptools", "pip", "wheel",
    }
    components = []
    for dist in sorted(md.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower()):
        name = dist.metadata.get("Name") or ""
        version = dist.version or ""
        if not name or name.lower() in build_only:
            continue
        entry = {
            "name": name,
            "version": version,
            "license": dist.metadata.get("License") or "",
            "license_expression": dist.metadata.get("License-Expression") or "",
            "home_page": dist.metadata.get("Home-page") or "",
            "project_urls": dist.metadata.get_all("Project-URL") or [],
            "files": [],
        }
        safe_name = "".join(c if c.isalnum() or c in "-_." else "_" for c in name)
        dest_dir = target / safe_name
        try:
            files = dist.files or []
        except Exception:
            files = []
        for item in files:
            filename = str(item)
            upper = os.path.basename(filename).upper()
            if not any(token in upper for token in ("LICENSE", "COPYING", "NOTICE", "COPYRIGHT")):
                continue
            src = Path(dist.locate_file(item))
            if not src.is_file():
                continue
            try:
                dest_dir.mkdir(parents=True, exist_ok=True)
                destination = dest_dir / os.path.basename(filename)
                if not destination.exists():
                    shutil.copy2(src, destination)
                entry["files"].append(str(destination.relative_to(bundle)).replace("\\", "/"))
            except OSError:
                continue
        components.append(entry)
    payload = {
        "schema": "frreact.third_party_components/1",
        "generated_from": "build-venv distributions",
        "components": components,
    }
    with open(bundle / "THIRD_PARTY_COMPONENTS.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("collected %d components, %d license files" % (
        len(components), sum(len(item["files"]) for item in components)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
