# Example data

The installer, source ZIP and application bundle do not include example projects. Optional example data is distributed separately in the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0) as three split ZIP assets:

- `FRReact_front-v1.0-examples-part1.zip`
- `FRReact_front-v1.0-examples-part2.zip`
- `FRReact_front-v1.0-examples-part3.zip`

Download all three parts, extract them into the same folder so they merge into one `examples` folder, then run `examples\reassemble_examples.cmd`. The script joins `example2\dataset\volume.uint16.raw.part1`, `part2` and `part3` into `example2\dataset\volume.uint16.raw` and checks its SHA-256. After reassembly, example2 is the complete 55R volume in its original RAW form (`examples\example2\dataset\volume.uint16.raw`, 5,060,000,000 bytes) plus its scan metadata (`examples\example2\dataset\dataset_manifest.json`). Open an example with **File → Open Project** or `python -m frreact_workbench --project examples\example1`; to import example2's RAW yourself, use **File → New Project (CT RAW)** with the values listed in [docs/quick-start.md](docs/quick-start.md#download-and-open-an-example-project).

| Item | example1 (preserved) | example2 (complete 55R volume) |
| --- | --- | --- |
| Source | Earlier synthetic/pilot 128³ CT crop | Complete `55R-1W109-111` grayscale volume from the local source project `projects/55R-1W109-111_entire` (read-only source) |
| Shape (ZYX) | 128 × 128 × 128 | 2200 × 2300 × 500 |
| RAW bytes | 4,194,304 | 5,060,000,000 |
| RAW SHA-256 | `03ae2157b1a0ecd965c8c3c3e9034e269b22acc2805afad16dcde40767a4737a` | `fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d` |
| Geometry metadata | inferred spacing / unknown origin | measured source spacing and origin; direction evidence unknown |
| Project contents | One full-volume rectangle ROI, attenuation-class phases, and legacy exchange export | Complete grayscale volume and scan metadata only; no ROI, rock model, flow assignment, or derived exports |

Example2 was copied byte-for-byte from the complete 55R-1W109-111 volume `projects/55R-1W109-111_entire/dataset/source_dragonfly.raw` (5,060,000,000 bytes; source RAW SHA-256 `fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d`; source title `FdkRecon-ushort-500x2300x2200`; source GUID `DCA5E23B4CFF4363B97816DD4B098690CxvChannel`; source shape ZYX `[2200, 2300, 500]`). The source project has a measured spacing of `9.69913e-06 m` per axis and measured origin `[-4.849565e-06] m`; direction evidence remains `unknown` (identity matrix metadata only). The example manifest records the relative path `dataset/volume.uint16.raw` and the scan metadata; it contains no local absolute path.

The dataset manifest and `scripts/build_example2_55r.py` record this provenance. Example1 was not modified, and its raw hash differs from example2.

## Permission and interpretation notes

- Public distribution of the complete 55R grayscale volume and its scan metadata, together with example1, with FRReact_front v1.0 was authorized by the project owner on 2026-12-23. This supersedes the earlier 2026-12-16 authorization, which covered only a 160³ crop and its derived files. No separate data license is included. See `examples/example2/PUBLIC_DATA.md` after extraction before re-exporting.
- Example2 ships with no precomputed ROI, rock phases, flow regions or exports. Any ROI, segmentation, pore candidate or flow mapping you create in example2 is unvalidated until reviewed; mineral identification and physical properties require independent evidence such as SEM/EDS and measurements.
- Example1 phase labels are attenuation classes and pore candidates only.
- The 3D preview samples or crops only the display; it never changes the saved volume/ROI geometry or the quantitative export arrays.
