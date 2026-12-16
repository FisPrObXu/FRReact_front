# Included examples for FRReact_front 1.0

Use **File → Open Example → Example 1** or **Example 2 (55R)** (or the installer shortcuts, or `--example example1|example2`). The bundled folder is never opened directly: the app copies the example into a writable user folder (`Documents/FRReact/examples/<name>` by default, or `FRREACT_FRONT_EXAMPLES_DIR`) and opens that copy. A copy of the same bundled version is reused; when a new build changes the bundled example content, the stale copy is refreshed.

| Project | What to open |
| --- | --- |
| [example1](example1/) | Preserved small 128 × 128 × 128 CT project with a full-volume rectangle ROI and a legacy OpenLB exchange export. |
| [example2](example2/) | Rebuilt from a real 160 × 160 × 160 crop of `55R-1W109-111`, with two ROIs (a rectangle and a non-rectangular mask ROI with a hole and side notch), a [structure export](example2/structure_export/), and a legacy exchange export. |

Example1 and example2 are no longer the same data: example1 uses the earlier 128³ crop; example2 uses the 55R crop with measured spacing, derived measured origin, and unknown direction evidence. Project ROI coordinates apply to the included volume; `dataset/dataset_manifest.json` records the source bounds in the original source grid. See [DATA_NOTES.md](../DATA_NOTES.md) for hashes, provenance, and the example data permissions.

A local verification report is generated when you export the structure again. See [the example2 notes](example2/PUBLIC_DATA.md).

The crop is ready to use. Rebuilding it requires the original, separately held CT project. If you have that project, run the following command to read its volume in read-only mode.

```powershell
.\.venv\Scripts\python.exe scripts\build_example2_55r.py
```
