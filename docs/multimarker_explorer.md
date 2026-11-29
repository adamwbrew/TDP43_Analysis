# Multi-marker spatial atlas

The **Multi-marker atlas** tab extends the existing explorer with the fifteen downloaded numerical panels. Choose markers, a measurement and a PLA arm to compare the Homecage mean, Running mean and signed difference. The same six animals supply both arms; HK1 and PFKP remain separate. More marker measurements do not add biological replication.

After downloading the repository, extract `outputs/app/COMET_Explorer.zip` and open its `index.html` (or use the Mac launcher for automatic extraction). Wait for the atlas loading message to finish. The saved app includes its compact measured-data bundle and requires no Python, raw files or internet for viewing. Use a current Chrome, Edge, Firefox or Safari: the bundle is expanded locally using the browser's gzip decompression support. The original condition-difference, alignment and support tabs remain available.

Use the header’s **Light/Dark switch** for your preferred interface. Measurement/marker choices stay visible; display/cutoff settings, coordinate tools and calculation explanations open on demand. The choice of theme does not change measurement values or scientific colours.

## How to explore

1. Start with **marker-associated PLA count**. Select up to four markers and one PLA arm. Each marker has Homecage, Running and comparison panels. Shared scales compare the same measurement; intensity channels retain separate scales.
2. Look at both means behind a difference. A warm positive signed difference means a higher Running mean; a cool negative difference means a lower Running mean. White is zero, while undefined values retain neutral spatial context. The outline follows the historical detected PLA/ChAT footprint, including gaps; it is not a tissue boundary.
3. Select a rectangular coordinate window and inspect its section contributions. Values are calculated from objects within the window, rather than averaging the visible heatmap's bin values. Review numerators, denominators, measurement-defined section N and each animal. The window is not an anatomical annotation.
4. **Zoom directly into the maps.** The atlas always chooses the finest supported calculated grid: 100-unit bins for the whole-field overview, then progressively smaller bins down to 1 export unit as you zoom or select a small coordinate window, within a 400 × 400 cell budget. There is no manual bin-width control in this tab. Close views expose exact PLA dots and optional exported bounding boxes. Hover for original measurements and source references in the table below each map. Ordinary zoom changes displayed detail without changing analysis-window statistics. Partner-object summaries retain their measured 100-unit grid because detailed partner coordinates are unavailable. The [zoom guide](zoom_detail.md) explains detail and exports.
5. Use joint-marker combinations only after checking the eligible/unknown counts. **All** requires every selected positive signal; **any** requires at least one. Explicit positive/negative combinations describe the selected markers only. A marker omitted from the selection is unconstrained. Intersection patterns are exclusive among the selected markers, not globally exclusive biological identities.
6. Open **Export figures** in Differences, or use the atlas map’s own export buttons. Export the selected map as fixed-width **8,000-pixel PNG** or **SVG**, and retain its bin/region table. Export dimensions affect drawing sharpness; the calculated bin width determines the analytical spatial detail.

## Data and sample relationships

The intake has 182 CSVs and 46,244,788 exported rows across ChAT, DAPI, GAD1, GAD65/67, GFAP, Iba1, MAP2, NDUFS1, NeuN, PV, SDHA, cFos, pTDP43, VGLUT2 and VGLUT3. These totals include repeated exports and the same PLA detections measured repeatedly against different markers.

The twelve completed ChAT files are anchored to the existing cohort by source hashes. Row source-image and region identity plus exact repeated PLA measurements support correspondence to the other panels. The selected 180 panel-section counterparts exclude ChAT4978 in favor of5403 and overlapping VGLUT24991 in favor of5404. The latter is an exact PLA subset, not independent replication; its cause is not inferred. Preserve both exports in the registry and audit.

One canonical population contains 310,024 PLA detections. Object IDs change between marker panels. Matching uses the same section and nine exact attributes: bounding-box extrema, area, intensity and three diameters. Sixteen rows participate in duplicate keys and are excluded from joint-marker linkage. Their own panel rows remain in independent single-marker summaries. Unknown linkage is never converted into a negative marker flag.

## Calculations and worked examples

The [calculation registry](../metadata/multimarker_calculations.json) records all32definitions. The [data dictionary](../metadata/multimarker_data_dictionary.json) explains every raw field and the measured-data cache; the [analysis policy](../metadata/multimarker_analysis_policy.json) records sample relationships and missing-value rules. The original nineteen definitions remain in [Calculation functions](calculation_functions.md). Let a section-window contain `n = 10` PLA detections, of which `k = 4` have the selected marker flag. Suppose their total PLA area is `5`, the marker-positive objects' total PLA area is `3`, and actual exported overlap area sums to `1.5`.

| Measurement | Formula | Example and meaning |
|---|---|---|
| Marker-associated PLA count | `k` | 4 detected PLA have the marker flag |
| Marker-associated PLA fraction | `k / n` | 0.4, or 40% of PLA; the registry states the displayed units |
| Marker-associated PLA percentage | `100 × k / n` | 40%; preserves the older fraction as a separate0–1measurement |
| Marker-associated PLA area fraction | `sum(area of positive PLA) / sum(all PLA area)` | 3/5 = 0.6; uses the whole areas of positive detections |
| Total overlap area | `sum(exported overlap area)` | 1.5 exported area units; uses only the overlapping portions |
| Area-weighted overlap percentage | `100 × sum(overlap area) / sum(PLA area)` | 30%; differs from both the positive-object area fraction and the mean object overlap percentage |
| Mean or median PLA overlap percentage | Mean or median of exported PLA-row overlap percentages | Every object has equal weight; select all PLA or marker-positive PLA explicitly |
| Reverse partner association | `100 × partner objects with PLA flag / all partner objects` | If 6 of 30 partner detections have the PLA flag, this is20%, with a different denominator from40% above |

Overlap sums are sums of object measurements, not union tissue area. Summing the same PLA's overlap across markers can count common regions repeatedly. PLA-row `Average Intensity` measures PLA; partner-object intensity comes from separate partner rows. Neither is automatically a calibrated protein abundance or comparable across stains.

For each metric, calculate one section value first, average defined section values equally within each condition, then compare the two means. With section counts Homecage `[0,4,8]` and Running `[3,6,9]`, `H=4`, `R=6`, signed difference=`2`, percent change=`50%`, and log2 fold change=`log2(1.5)≈0.585`.

Counts and sums include assumed empty-section zeros and use all three sections. Object means, fractions and quantiles are undefined without their required objects/denominators; show their defined-section N. Missing exports, malformed attributes and unknown flags are not empty biological bins. Zero Homecage makes percent change undefined; log ratios require positive means. No pseudocount is added.

For a combination, the denominator consists of uniquely linked PLA with known flags for all selected markers. If10PLA are present but only8are eligible, and3match, the eligible fraction is3/8, not3/10. The2excluded objects must be shown. A joint signal pattern describes exported spatial associations, not cell identity, physical binding or a validated cell type.

Leave-one-animal-out ranges show how a selected result changes when one animal is omitted. They are descriptive sensitivity checks, not confidence intervals, significance tests or additional experiments. HK1 and PFKP remain separate throughout.

## Source images and acquisition scope

The shared folder lists three141.35GB OME-TIFFs. Drive could not preview them; no fluorescence-pixel or segmentation-quality review is claimed. The first source collection also supplied a26-page acquisition report and jobfile.xml. These document sequential staining and targets with no supplied numerical panel, including Calcineurin A, Hexokinase, GammaEnolase, Calbindin, Homer1bc, G3BP1, PFKP, FOXP2, pCREB, VGLUT1, CTIP2 and TDP43. The availability catalog distinguishes these from quantitative inputs.

The XML reports PhysicalSizeX/Y=0.28 without explicit unit attributes. That acquisition setting does not establish the mapping of final processed TIFF pixels to HALO coordinates. Positions remain bounding-box midpoints; no scale bars, new calibration, masks or physical3D anatomy are inferred. Full image downloads are unnecessary for this authorized exploratory analysis. Small source crops could later support optional image-linked review.

## Rebuild and validate

From the project environment:

```bash
python scripts/build_multimarker_data.py --data-dir "/Users/adambrewer/Desktop/Coding/TDP43_Analysis/data/drive_import_2026-11-29/Data"
python scripts/build_multimarker_report.py
python scripts/build_comet_core_explorer.py
python scripts/execute_notebook.py TDP43_COMET_analysis.ipynb
python -m unittest discover -s tests
```

The raw extraction streams CSV chunks, checks input hashes and saves an immutable compact run. Viewing and subsequent analysis reuse its selected cache. Numerical tables, figures, extraction/linkage diagnostics and source hashes are saved under `outputs/multimarker/`; report outputs use `outputs/multimarker_report/`. A pointer selects a run rather than overwriting its predecessor. No cloud uploads or Git publication are performed by rebuilding. After the app build, `python scripts/build_app_bundle.py` refreshes its compressed distribution for a deliberate Git update.

## Data to app workflow

The scientific flow below describes intake and calculation. The [current distribution diagram](appendix/diagrams/distribution_flow.svg) adds app bundling, Git download and verified extraction before viewing. Public app/results include derived object measurements and coordinates; raw source exports, source download archives and microscopy files remain in ignored local folders.

```mermaid
flowchart TD
    A[182 local marker CSVs and download hashes] --> B[Verify source image region and canonical ChAT hashes]
    B --> C[Select180 completed panel section exports]
    B --> D[Retain two repeat exports in audit]
    C --> E[Exact PLA attribute matching within each section]
    E --> F[Shared PLA positions with marker flags and overlap]
    E --> G[Quarantine ambiguous joint matches]
    C --> H[Stream partner objects into100 unit sufficient summaries]
    F --> I[Per section bin or selected window calculations]
    G --> I
    H --> I
    I --> J[Equal section condition means with defined N]
    J --> K[Signed difference percent change or log2 ratio]
    K --> L[Detailed atlas region inspection figures and tables]
    F --> M[Compact gzip bundle with local browser decompression]
    H --> M
    M --> L
```

The numerical methods follow [NumPy histogram conventions](https://numpy.org/doc/stable/reference/generated/numpy.histogram2d.html), including explicit edges and coordinate orientation. Browser display uses [Plotly heatmaps](https://plotly.com/javascript/reference/heatmap/) with smoothing disabled and [documented events](https://plotly.com/javascript/plotlyjs-events/). Compact offline loading uses the browser's [Compression Streams API](https://developer.mozilla.org/en-US/docs/Web/API/Compression_Streams_API). These technical capabilities do not validate anatomical correspondence or biological conclusions.
