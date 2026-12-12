"""Compatibility entry point for existing command lines."""

import sys

if __name__ == "__main__":
    import runpy
    runpy.run_module("frreact_workbench.cli", run_name="__main__")
else:
    from frreact_workbench import cli
    sys.modules[__name__] = cli
