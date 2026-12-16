"""Compatibility wrapper for the first-party handoff builder module.

The implementation now lives in ``frreact_workbench.core.handoff_structure_package``
so the frozen Windows application imports it normally without loading a file
relative to the source tree.  Existing scripts and tests keep this entry point.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from frreact_workbench.core.handoff_structure_package import *  # noqa: F401,F403,E402
from frreact_workbench.core.handoff_structure_package import main  # noqa: E402


if __name__ == "__main__":
    sys.exit(main())
