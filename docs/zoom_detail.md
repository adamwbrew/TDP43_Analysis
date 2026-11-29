# Zooming into measured spatial detail

The **bin-size selector appears only beside the measurements in Exploratory differences**. Its default, **Auto**, selects the finest usable calculated detail for the current view. Fixed **100, 250, 500 and 1,000 export-unit** choices retain the selected saved grid while you zoom. This one selector also controls the separate detailed window on that tab.

The **Multi-marker atlas always chooses detail automatically** from its selected coordinate window or zoomed viewport. Alignment review and observed support independently use their finest saved **100-unit** grid and complete cached PLA-position detail. They do not inherit a coarser choice from Differences. Observed-support and partner-object grids retain the limits of their available source summaries.

The automatic progression is **100 → 50 → 25 → 10 → 5 → 2 → 1 exported-coordinate units**. The planner selects the finest usable width for the inspected area, keeping each calculated grid within 400 rows and 400 columns. The status line reports its actual width and object detail. A 1-unit bin is a numerical partition of the exported coordinates, not a claim of 1 µm optical resolution. Positions remain bounding-box midpoint proxies.

For a fresh Git download, extract `outputs/app/COMET_Explorer.zip` before opening `index.html`; the Mac launcher or local server can restore it automatically. The compressed package contains the same full calculated detail. The **Light/Dark switch** changes interface surfaces and Plotly labels while retaining scientific colours, values and coordinate ranges.

## Reading close views

- At the whole-field scale, the original saved measurements and grids remain available.
- With automatic detail, narrowing the viewport calculates smaller bins from the same full-precision source positions. A fixed Differences choice keeps its saved bin values at every magnification. No smoothing or spatial interpolation creates intermediate values.
- At close range, exact object-position dots expose the individual detections. Hover updates the table below that image with the section, source object and available size, intensity, association and native-coordinate measurements. Click to hold a selection so you can move to the table; **Resume hover** follows the pointer again. Dots are location context; their colors are not an extra condition-effect estimate.
- The optional **exported bounding boxes** show measured rectangles transformed by the existing section matrices. They are not segmentation contours, fluorescence pixels or cell shapes. Point radius is a visual glyph size, whereas rectangle dimensions come from the raw exports.
- Panning keeps the same calculated detail level and shared display scale when possible. Further zoom can select a finer level. A display-only contrast range may adapt when the level changes; the active width, limits and saturated-bin counts remain explicit. Custom ranges remain available.
- Reset zoom restores the whole-field view. To inspect a fixed grid, choose its width in the Differences measurement controls; the other tabs continue using their own finest usable detail.

Each bin still has the same scientific calculation: compute one measurement within each section, average the defined section values equally by condition, and compare the two condition means. Smaller bins commonly contain fewer objects. Count magnitudes across different bin widths are not directly comparable because the bin areas differ. Three animals per condition remain three animals per condition at every zoom.

## Crisp drawing and unobstructed inspection

Map details appear in a table **below each image**, including condition means, defined-section N, section contributions and available source identity. They remain readable after the pointer leaves the image. Clicking holds a selection until **Resume hover** is chosen. Alignment, support and the separate detail views also use below-image readouts. Tables identify the selected coordinates and grid. After changing the measurement or zoom level, inspect a bin again to read that calculation.

Wheel zoom, rectangle zoom and the map controls request measured detail. The calculation waits briefly for the gesture to settle. The status distinguishes a cropped viewport at the saved bin size from a genuinely finer calculation. Use the map's zoom tools rather than browser page magnification to change the data window.

At close scales, the app draws each existing calculated cell with exact **SVG edges and its existing color**. This avoids stretching a small bitmap as you zoom; point and outline geometry stays sharp. Large grids can use nearest-cell raster drawing until fewer cells are visible. There is no color smoothing or invented sub-bin variation. The actual bin width remains the limit of each calculated statistic.

Observed-support counts still refer to the saved PLA-or-ChAT grid. Those cells become sharp when enlarged, but cannot be honestly subdivided using the PLA point cache alone. Independent partner-marker maps likewise retain their measured 100-unit summaries. Exact PLA dots are explicitly separate position context, not finer partner measurements.

## Windows and exports

In the multi-marker atlas, the **analysis coordinate window** controls the section table and region statistics. Ordinary map zoom changes the **display viewport** and its local binning. Use the explicit window controls to change the analysis region. This preserves a stable region summary while exploring its finer spatial structure.

**Inspect a window** in Differences follows the same bin-size choice as its main maps. With **Auto**, it computes the finest usable local grid. With a fixed width, it crops the corresponding saved grid. A tile touching the window boundary still reports the statistic for its complete original bin, including its portion outside the window. Exact PLA dots are selected by their positions inside the window. Inspect the reported bin bounds when comparing tile totals with the visible dots.

PNG and SVG downloads retain the chosen view's actual calculated grid and enabled object layers. **Current map zoom** exports the adaptive grid when Differences uses **Auto**, or crops the selected saved grid when a fixed width is chosen. **Fine detailed window** follows that same selector. PNG remains fixed at 8,000 pixels wide. SVG keeps vector tiles, object glyphs and bounding boxes scalable. The exported settings record the current grid width and viewport; bin tables correspond to the displayed calculation. Choosing more output pixels would not change the source measurements.

Independent partner-marker objects are retained as measured 100-unit spatial summaries. Their maps do not gain fabricated fine positions when zoomed. PLA context can still be inspected separately; it is labeled as PLA rather than partner-object geometry.

## Reproducible geometry and numerical policy

`scripts/build_object_geometry.py` reads the twelve selected ChAT source tables, verifies hashes before and after reading, checks object IDs and CSV rows against the canonical point order, and transforms all four exported box corners with the existing matrices. The immutable selected cache is recorded in `outputs/object_geometry/latest_run.json`. It preserves original native and transformed aligned extrema; the app stores compact dimensions indexed to the matching midpoints.

Raw source tables, historical result caches, section assignments and alignment transforms are unchanged. The original saved whole-field figures remain valid. This update adds view-dependent calculations and drawing layers to the app; it does not repeat the biological experiment or add optical evidence.

The public app bundle contains derived object positions and attributes; it is not a data-free viewer. Raw export/source folders remain ignored. See [the distribution workflow](appendix/diagrams/distribution_flow.svg) and [opening instructions](../README.md#open-the-app--no-installation).
