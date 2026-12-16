# Example data

[example1](examples/example1/) and [example2](examples/example2/) are ready-to-open projects. Each includes its own copy of the CT crop, saved ROI geometry, unvalidated attenuation-class phases, and export files so the complete workflow can be inspected offline on a workstation.

| Item | example1 (preserved) | example2 (rebuilt, 55R) |
| --- | --- | --- |
| Source | Original synthetic/pilot 128³ pilot crop shipped with the earlier examples | Real `55R-1W109-111` CT crop from the local source project `projects/55R-1W109-111_entire` |
| Shape (ZYX) | 128 × 128 × 128 | 160 × 160 × 160 |
| RAW bytes | 4,194,304 | 8,192,000 |
| RAW SHA-256 | `03ae2157b1a0ecd965c8c3c3e9034e269b22acc2805afad16dcde40767a4737a` | `c01190a401ac876d3216936eceafe74c0de53eedd9428028355e7a87cc6c9a87` |
| Geometry metadata | inferred spacing / unknown origin | measured source spacing and derived measured origin; direction evidence unknown |
| ROIs | One full-volume rectangle | Two ROIs: rectangular `55R crack band` and non-rectangular `55R inclusion ring`; the ring is a mask ROI with a hole and side notch |

Example2 was rebuilt from the real 55R crop `Z=[800,960)`, `Y=[800,960)`, `X=[170,330)` of `projects/55R-1W109-111_entire/dataset/source_dragonfly.raw` (5,060,000,000 bytes; source RAW SHA-256 `fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d`; source title `FdkRecon-ushort-500x2300x2200`; source GUID `DCA5E23B4CFF4363B97816DD4B098690CxvChannel`; source shape ZYX `[2200, 2300, 500]`). The source project has a measured spacing of `9.69913e-06 m` per axis and measured origin `[-4.849565e-06] m`; the crop origin is the source origin plus the crop index offset multiplied by the measured spacing. Direction evidence remains `unknown` (identity matrix metadata only).

The dataset manifest and `scripts/build_example2_55r.py` record this provenance. Example1 was not modified, and its raw hash differs from example2.

## Permission and interpretation notes

- Public distribution of this crop and its derived files with FRReact_front v1.0 was authorized by the project owner on 2026-12-16. No separate data license is included. See [the example notes](examples/example2/PUBLIC_DATA.md) before re-exporting.
- Phase labels in both projects are attenuation classes and pore candidates only. Mineral identification and physical properties require independent evidence such as SEM/EDS and measurements.
- Example2's `structure_export/` contains the primary structure data package (bbox shape `90 × 90 × 130`, 386,666 ROI voxels, 327,119 pore-candidate voxels) and its legacy `export/` package. Export arrays use half-open source indices and relative paths.
- The 3D preview samples or crops only the display; it never changes the saved volume/ROI geometry or the quantitative export arrays.
