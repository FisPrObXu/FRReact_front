"""Field-manifest and read-only verification tests for the handoff builder."""
import os
import sys

import pytest

from frreact_workbench.core.dataset import Volume
from frreact_workbench.core.flow import default_regions
from frreact_workbench.core.pipeline import build_model_from_histogram, roi_histogram
from frreact_workbench.core.structure_export import export_structure_package

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import handoff_structure_package as hs  # noqa: E402


@pytest.fixture()
def package(demo_project, synthetic_volume, tmp_path):
    volume = Volume(synthetic_volume["manifest"])
    hist = roi_histogram(volume, demo_project.rois, bins=64)
    model, _ = build_model_from_histogram(hist, classes=3)
    demo_project.model = model
    demo_project.flow = default_regions(model, source="manual")
    demo_project.save()
    out = tmp_path / "structure_export"
    export_structure_package(str(out), demo_project, include_geometry=True)
    return str(out)


@pytest.fixture()
def verified(package):
    return hs.verify_package(package)


def test_package_reverifies_without_errors(verified):
    assert verified["errors"] == []
    assert verified["checks"]["vti_gray_matches_raw"] is True
    assert verified["checks"]["pore_within_roi"] is True
    assert verified["checks"]["flow_parameters_absent"] is True


def test_field_manifest_documents_every_array(package, verified):
    doc = hs.build_field_manifest(package, verified, "unit_test")
    fields = {f["path"]: f for f in doc["array_fields"]}
    gray = fields["arrays/roi_gray.uint16.raw"]
    assert gray["dtype"] == "uint16"
    assert gray["endianness"] == "little"
    assert gray["axis_order"] == "ZYX" and gray["order"] == "C"
    assert gray["unit"] == "CT intensity (raw)"
    assert gray["shape_zyx"] == [9, 12, 10]
    assert gray["bytes"] == 9 * 12 * 10 * 2
    assert len(gray["sha256"]) == 64
    assert gray["required"] is True

    mask = fields["arrays/roi_mask.uint8.raw"]
    assert mask["labels"] == {"0": "outside_roi", "1": "inside_roi"}
    pore = fields["arrays/pore_candidate.uint8.raw"]
    assert pore["unit"] == "1 (pore candidate)"
    assert pore["labels"]["1"] == "algorithm_candidate_unvalidated"

    vti = fields["geometry.vti"]
    assert vti["dtype"].startswith("multi-array")
    assert set(vti["arrays"]) == {"roi_gray", "envelope", "roi_mask",
                                  "rock_phase_label", "pore_candidate",
                                  "hydraulic_domain_label",
                                  "hydraulic_domain_provenance"}


def test_field_manifest_coordinates_and_optional_files(package, verified):
    doc = hs.build_field_manifest(package, verified, "unit_test")
    assert doc["original_volume_index"]["bbox_zyx_half_open"] == [[1, 10],
                                                                  [3, 15],
                                                                  [2, 12]]
    assert len(doc["original_volume_index"]["rois"]) == 1
    assert {r["shape_kind"] for r in doc["original_volume_index"]["rois"]} == {
        "rectangle"}
    coords = doc["coordinates"]
    assert coords["spacing_evidence"] == "assumed"
    assert coords["origin_evidence"] == "unknown"
    assert coords["unit_status"] == "assumed"
    assert doc["pore_candidate"]["status"] == "candidate_only"
    assert doc["pore_candidate"]["rule"] == "lowest_attenuation_class"
    assert "Pbase13881" in doc["pore_candidate"]["provenance_statement"]
    optional = {f["path"]: f for f in doc["optional_files"]}
    assert optional["migration/flow_assignment.draft.json"]["present"] is True
    assert optional["migration/flow_assignment.draft.json"]["required"] is False
    assert "φ" in doc["not_included"]["porosity"]
    assert "permeability" in doc["not_included"]
