"""Application-owned file logging."""
from __future__ import annotations

import logging
import os
import sys
import traceback
from logging.handlers import RotatingFileHandler
from typing import Optional

from . import app_paths

LOGGER_NAME = "frreact_workbench"
_CONFIGURED = False


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    global _CONFIGURED
    logger = logging.getLogger(LOGGER_NAME)
    if _CONFIGURED:
        return logger
    os.makedirs(app_paths.logs_dir(), exist_ok=True)
    handler = RotatingFileHandler(
        app_paths.log_file(), maxBytes=2 * 1024 * 1024, backupCount=3,
        encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.propagate = False
    _CONFIGURED = True
    return logger


def close_logging() -> None:
    """Flush and close application log handlers before lifecycle cleanup.

    On Windows an open RotatingFileHandler keeps ``frreact_front.log`` locked,
    which would make ``--uninstall-cleanup`` unable to remove the logs folder.
    """
    global _CONFIGURED
    logger = logging.getLogger(LOGGER_NAME)
    for handler in list(logger.handlers):
        try:
            handler.flush()
            handler.close()
        except Exception:  # noqa: BLE001
            pass
        logger.removeHandler(handler)
    _CONFIGURED = False


def install_excepthook(logger: Optional[logging.Logger] = None) -> None:
    target = logger or logging.getLogger(LOGGER_NAME)
    previous = sys.excepthook

    def _hook(exc_type, exc, tb):
        try:
            target.error("Unhandled exception:\n%s",
                         "".join(traceback.format_exception(exc_type, exc, tb)))
        except Exception:
            pass
        previous(exc_type, exc, tb)

    sys.excepthook = _hook


__all__ = ["LOGGER_NAME", "configure_logging", "close_logging", "install_excepthook"]
