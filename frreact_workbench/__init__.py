"""Windows desktop interface for FRReact."""
from __future__ import annotations

import os


def _sanitize_cuda_path() -> None:
    """Point CUDA_PATH at the packaged CUDA runtime when needed.

    Dragonfly installs can leave ``CUDA_PATH`` pointing at a directory without
    ``bin\\cudart64_12.dll``.  CuPy then fails in ``os.add_dll_directory`` even
    though the nvidia-cuda-runtime wheel provides a working runtime.  Prefer
    the local ``runtime\\cuda`` shim; leave a valid external toolkit untouched.
    """
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    local = os.path.join(root, "runtime", "cuda")
    local_dll = os.path.join(local, "bin", "cudart64_12.dll")
    value = os.environ.get("CUDA_PATH")
    valid = bool(value and os.path.isfile(
        os.path.join(value, "bin", "cudart64_12.dll")))
    if os.path.isfile(local_dll) and not valid:
        os.environ["CUDA_PATH"] = local
    elif value and not valid:
        os.environ.pop("CUDA_PATH", None)


_sanitize_cuda_path()

from .branding import (APP_TITLE, COMPONENT_VERSION, DISPLAY_NAME,
                       DISPLAY_SUBTITLE, FRONT_DESCRIPTION_ZH, FRONT_NAME,
                       LEGACY_PACKAGE_NAME, LEGACY_PLUGIN_TITLE,
                       LEGACY_PRODUCT_NAMES, PLATFORM_DESCRIPTION_EN,
                       PLATFORM_DESCRIPTION_ZH, PLATFORM_NAME,
                       PLATFORM_VERSION, PRODUCER_NAME, PRODUCER_PLATFORM,
                       PRODUCER_PLATFORM_VERSION, build_info)

__version__ = COMPONENT_VERSION
DISPLAY_SUBTITLE_ZH = PLATFORM_DESCRIPTION_ZH

__all__ = [
    "__version__", "APP_TITLE", "DISPLAY_NAME", "DISPLAY_SUBTITLE", "DISPLAY_SUBTITLE_ZH",
    "FRONT_NAME", "FRONT_DESCRIPTION_ZH", "PLATFORM_NAME",
    "PLATFORM_DESCRIPTION_EN", "PLATFORM_DESCRIPTION_ZH", "PLATFORM_VERSION",
    "PRODUCER_NAME", "PRODUCER_PLATFORM", "PRODUCER_PLATFORM_VERSION",
    "LEGACY_PRODUCT_NAMES", "LEGACY_PACKAGE_NAME", "LEGACY_PLUGIN_TITLE",
    "build_info",
]
