"""The current product version is 1.0 and has a single source."""
from __future__ import annotations

import frreact_workbench
from frreact_workbench import branding
from frreact_workbench import _version
from frreact_workbench.core import project


def test_single_version_source_is_1_0():
    assert _version.PRODUCT_VERSION == "1.0"
    assert _version.__version__ == "1.0"
    assert branding.COMPONENT_VERSION == "1.0"
    assert frreact_workbench.__version__ == "1.0"
    assert project.APP_VERSION == "1.0"


def test_data_schema_is_not_replaced_by_product_version():
    assert project.SCHEMA_VERSION == "1.1"
    assert branding.PLATFORM_VERSION == "2.5"


def test_aliases_share_runtime_and_version():
    import ctpro_workbench
    import frreact_front
    from frreact_front.core import project as other
    from frreact_front import _version as version
    assert other is project
    assert version is _version
    assert frreact_front.__version__ == ctpro_workbench.__version__ == project.APP_VERSION


def test_new_save_uses_component_version(demo_project):
    import json
    from pathlib import Path
    demo_project.save()
    saved = json.loads((Path(demo_project.root_dir) / "project.json").read_text(encoding="utf-8"))
    assert saved["app"]["version"] == _version.PRODUCT_VERSION
    assert saved["app"]["platform_version"] == branding.PLATFORM_VERSION
    assert saved["schema_version"] == project.SCHEMA_VERSION


def test_bridge_version_is_separate():
    from frreact_workbench.dragonfly import frreact_dragonfly_bridge as host
    from frreact_workbench.core import dragonfly_bridge as client
    assert host.PRODUCT_VERSION == _version.PRODUCT_VERSION
    assert host.BRIDGE_SCHEMA == client.BRIDGE_SCHEMA == "ctpro.dragonfly.bridge/1"
    assert host.BRIDGE_VERSION == "1.0.0"
    assert "channel_lut" in host.ALLOWED_ACTIONS and "channel_lut" in client.ALLOWED_ACTIONS
