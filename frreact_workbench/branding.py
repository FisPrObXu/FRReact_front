"""Single source of product names, platform version and build information.

The platform and desktop component have separate version sources.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Optional

from ._version import PRODUCT_VERSION

PLATFORM_NAME = "FRReact"
PLATFORM_DESCRIPTION_EN = "Fluid–Rock Reactive Transport Simulator"
PLATFORM_DESCRIPTION_ZH = "流体—岩石反应输运模拟平台"
PLATFORM_VERSION = "2.5"

FRONT_NAME = "FRReact_front"
FRONT_SUBTITLE = "CT Explorer / Rock Modeler"
FRONT_DESCRIPTION_ZH = "为 FRReact 平台准备 CT 图像、三维结构与结构数据包"

# Component version follows the single product version source in
# ``frreact_workbench/_version.py``.  Platform version is independent (FRReact 2.5).
COMPONENT_VERSION = PRODUCT_VERSION

# Read the build identity when a release provides one.
BUILD_ENV = "FRREACT_FRONT_BUILD"
BUILD_INFO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "build_info.json")


def build_info() -> Dict[str, Optional[str]]:
    """Return the real component build identity for the About page/logs."""
    info: Dict[str, Optional[str]] = {
        "build_id": str(os.environ.get(BUILD_ENV) or "local-source"),
        "built_at": None,
        "source": "source-tree",
    }
    try:
        with open(BUILD_INFO_FILE, "r", encoding="utf-8-sig") as handle:
            payload = json.load(handle)
        if isinstance(payload, dict):
            for key in ("build_id", "built_at", "source"):
                if payload.get(key):
                    info[key] = str(payload[key])
    except (OSError, ValueError):
        pass
    return info


DISPLAY_NAME = FRONT_NAME
DISPLAY_SUBTITLE = PLATFORM_DESCRIPTION_EN
APP_TITLE = FRONT_NAME
PRODUCER_NAME = FRONT_NAME
PRODUCER_PLATFORM = PLATFORM_NAME
PRODUCER_PLATFORM_VERSION = PLATFORM_VERSION

# Historical product names are accepted when reading old files and projects.
LEGACY_PRODUCT_NAMES = ("FRLBM", "FRPETSc", "CTPro", "CTpro")
LEGACY_PACKAGE_NAME = "ctpro_workbench"
LEGACY_PLUGIN_TITLE = "FRLBM Native Bridge"

# Environment variables: the first name is canonical; the historical names
# are still honoured so existing launchers and research scripts keep working.
GPU_PREFERRED_NAME_ENVS = (
    "FRREACT_FRONT_GPU_PREFERRED_NAME",
    "FRREACT_GPU_PREFERRED_NAME",
    "CTPRO_GPU_PREFERRED_NAME",
    "FRLBM_GPU_PREFERRED_NAME",
)
GPU_BACKEND_ENVS = ("FRREACT_FRONT_GPU_BACKEND", "CTPRO_GPU_BACKEND",
                    "FRLBM_GPU_BACKEND")

__all__ = [
    "PLATFORM_NAME", "PLATFORM_DESCRIPTION_EN", "PLATFORM_DESCRIPTION_ZH",
    "PLATFORM_VERSION", "FRONT_NAME", "FRONT_SUBTITLE", "FRONT_DESCRIPTION_ZH",
    "PRODUCT_VERSION", "COMPONENT_VERSION", "BUILD_ENV", "build_info", "DISPLAY_NAME",
    "DISPLAY_SUBTITLE", "APP_TITLE", "PRODUCER_NAME", "PRODUCER_PLATFORM",
    "PRODUCER_PLATFORM_VERSION", "LEGACY_PRODUCT_NAMES", "LEGACY_PACKAGE_NAME",
    "LEGACY_PLUGIN_TITLE", "GPU_PREFERRED_NAME_ENVS", "GPU_BACKEND_ENVS",
]
