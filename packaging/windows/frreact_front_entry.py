"""Frozen entry point for the FRReact_front Windows desktop application."""
from __future__ import annotations

import multiprocessing
import sys


def main() -> int:
    from frreact_workbench.__main__ import main as app_main
    return int(app_main() or 0)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
