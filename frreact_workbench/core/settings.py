"""Small JSON settings store in the application-owned settings directory."""
from __future__ import annotations

import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from . import app_paths

SETTINGS_SCHEMA = "frreact.settings/1"
MAX_RECENT = 12


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SettingsStore:
    """Persistent application settings.

    The file is replaced atomically after copying the previous valid file to
    ``settings.json.bak``.  A damaged file is never overwritten before a
    readable backup has been considered.
    """

    def __init__(self, path: Optional[str] = None):
        self.path = os.path.abspath(path or app_paths.settings_file())
        self.backup_path = self.path + ".bak"
        self._data: Dict[str, Any] = {}
        self.load()

    def _defaults(self) -> Dict[str, Any]:
        return {
            "schema": SETTINGS_SCHEMA,
            "settings_id": uuid.uuid4().hex,
            "created_at": _now(),
            "updated_at": _now(),
            "window_geometry": "",
            "window_state": "",
            "last_directory": "",
            "last_project_parent": "",
            "recent_projects": [],
            "native_backend": "native",
            "gpu_backend": "auto",
            "show_hydraulic": False,
        }

    def _read(self, path: str) -> Optional[Dict[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                payload = json.load(handle)
            return payload if isinstance(payload, dict) else None
        except (OSError, ValueError):
            return None

    def load(self) -> Dict[str, Any]:
        payload = self._read(self.path)
        if payload is None and os.path.isfile(self.backup_path):
            payload = self._read(self.backup_path)
        data = self._defaults()
        if payload:
            known = {"settings_id", "created_at", "updated_at", "window_geometry",
                     "window_state", "last_directory", "last_project_parent",
                     "native_backend", "gpu_backend", "show_hydraulic"}
            for key in known:
                if key in payload:
                    data[key] = payload[key]
            if isinstance(payload.get("recent_projects"), list):
                data["recent_projects"] = [
                    str(item) for item in payload["recent_projects"]
                    if isinstance(item, str) and item.strip()
                ][:MAX_RECENT]
        data["schema"] = SETTINGS_SCHEMA
        self._data = data
        return data

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    def add_recent_project(self, path: str) -> None:
        absolute = os.path.abspath(path)
        items = [item for item in self._data.get("recent_projects", [])
                 if os.path.normcase(os.path.abspath(item)) != os.path.normcase(absolute)]
        items.insert(0, absolute)
        self._data["recent_projects"] = items[:MAX_RECENT]

    def recent_projects(self) -> List[str]:
        return [item for item in self._data.get("recent_projects", []) if item]

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        payload = dict(self._data)
        payload["schema"] = SETTINGS_SCHEMA
        payload["updated_at"] = _now()
        if os.path.isfile(self.path):
            # Keep the previous valid file before replacing it.
            if self._read(self.path) is not None:
                try:
                    shutil.copy2(self.path, self.backup_path)
                except OSError:
                    pass
        tmp = "%s.tmp.%s" % (self.path, uuid.uuid4().hex[:8])
        with open(tmp, "x", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)
        self._data = payload


__all__ = ["SETTINGS_SCHEMA", "MAX_RECENT", "SettingsStore"]
