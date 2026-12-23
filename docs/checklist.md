# Manual verification

Download the example projects from the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0) (see [DATA_NOTES.md](../DATA_NOTES.md)) or use your own project for GUI and export checks. Use a separately identified scan and a running Dragonfly session for native operations.

- [ ] Launch the workbench and open the project. Confirm shape, dtype, spacing, and their provenance indicators.

  ![Review a scan or demo before analysis](assets/steps/source-identity.svg)
- [ ] Resize the window (including a small or high-DPI logical area), scroll the side panels, and restore a hidden panel from **View** or the toolbar. Confirm the central view remains usable.

- [ ] Inspect XY, XZ, and YZ. Draw a cube and a cuboid, save, reopen, and compare their half-open bounds. Rotate a view clockwise/counterclockwise and confirm drawing, probing, and ROI bounds still use original voxel coordinates; verify four quarter turns return to the starting orientation.

  ![Draw and save a volumetric region](assets/steps/roi.svg)
- [ ] Confirm **Rock phases** and **Hydraulic domains** overlays are off at startup and after opening a project. Select an ROI row (including a mask ROI with a hole) and confirm the 2D yellow outline follows the exact mask; click blank list space or **Clear Selection** and confirm the ROI is still present. Select two rows and verify the active target is clear.

- [ ] Check 3D Preview. With no ROI selected, the target is the full sample; the status line shows actual sampling step and displayed shape, and auto sampling preserves memory bounds. Confirm CT grayscale is visible in Greyscale and as the base layer in Structure partitions/Hydraulic Domains. Select each ROI and confirm the 3D target/bounding box switches to that ROI, the masked grayscale and mask hole remain transparent where outside the mask, and no full-sample fallback occurs. Switch target to confirm crop/camera reset, then change mode/opacity/refresh the same target to confirm camera preservation. Verify a display crop does not alter saved volume geometry or export arrays.

  ![Set the 3D preview](assets/steps/crop.svg)
- [ ] Confirm annotation controls are absent: the ROI panel has no Annotation Brush/class/weight/undo controls, File has no Open Annotations, and 3D-ASE has no training or query actions.
- [ ] Run the histogram and adjust a threshold. Verify interval inclusion with a boundary intensity, including the uint16 upper edge if applicable.

  ![Apply and review phase boundaries](assets/steps/thresholds.svg)
- [ ] Select a connected component, assign a hydraulic domain, and clear a subset. Delete an overlapping ROI in a disposable project and inspect the surviving assignments.

  ![Clear assignments and check survivors](assets/steps/clear-domains.svg)
- [ ] Export a single ROI, a union, or separate packages. Review the exported files, dimensions, and geometry after extraction.

  ![Produce a verified structure package](assets/steps/export.svg)
- [ ] For Dragonfly, verify the bridge handshake and actual Channel GUID. Check capability states before invoking a native action.

  ![Confirm the selected Channel or ROI](assets/steps/df-connect.svg)
- [ ] Read back a native ROI or a MultiROI label and compare voxel counts and bounds. If it is used as a spatial class, check the final labels and overlap counts.

  ![Make a spatial class from the result](assets/steps/df-readback.svg)
- [ ] Record which interactive tools were only opened and which produced results. Verify source identity again before comparing runs.

  ![Record what the operator verified](assets/steps/operator-evidence.svg)

The [example walkthrough](validation.md) describes the separate example downloads and a local export review. A successful software or package check does not establish mineral identity or calibrated hydraulic properties.
