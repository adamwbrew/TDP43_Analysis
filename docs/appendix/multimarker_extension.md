# Multi-marker data and app extension

The fourth **Multi-marker atlas** tab extends the preserved three-view ChAT explorer with fifteen numerical panels. Its catalog has **32 measurements: the original 19 plus 13 additions**. The new information concerns the same six animals and twelve physical sections. HK1 and PFKP remain separate, with three animals per condition and the same animals appearing in both arms.

Use the [atlas guide](../multimarker_explorer.md) for scientist-facing controls and worked examples. The [main README](../../README.md) explains opening, serving and rerunning. The original [calculation chapter](calculations.md) remains the authority for the preserved nineteen-measurement view; the shared [multi-marker registry](../../metadata/multimarker_calculations.json) supplies the extended Python and browser definitions.

## From downloaded exports to linked maps

```mermaid
flowchart TD
    A[182 local pairwise marker exports and download checksums] --> B[Verify every source hash and row source image plus region]
    C[Historical ChAT source hashes section assignments and fixed transforms] --> B
    B --> D[Select 180 completed panel section counterparts]
    B --> E[Retain two overlapping exports in audit]
    D --> F[Compare exact PLA measurement multisets within each section]
    F --> G[One shared PLA population with fifteen marker attribute vectors]
    F --> H[Keep ambiguous rows in their own panel only]
    D --> I[Stream partner detections into sparse 100 unit summaries]
    G --> J[Immutable compressed dataset registry and validation]
    H --> J
    I --> J
    J --> K[Calculate a statistic inside each section bin or window]
    K --> L[Equal means of defined animal section values]
    L --> M[Separate HK1 and PFKP condition comparisons]
    M --> N[Notebook tables and representative high resolution figures]
    J --> O[Offline browser or optional local sidecar edition]
    O --> P[Linked atlas windows individual sections and marker combinations]
    P --> Q[8K PNG vector SVG bin tables and section tables]
```

The 182 CSVs contain **46,244,788 exported rows**, including repeats. Selecting 180 completed panel-section counterparts leaves **45,863,675 exported rows**. These totals include the same PLA detections exported repeatedly against different markers. They are not unique cells, molecules, animals or physical sections.

Each completed panel contains the same **310,024 PLA measurements**. The twelve completed ChAT source hashes match the historical assignment authority. The intake then checks each other panel's actual source-image and `Analysis Region` contents and exact repeated PLA measurements. A filename resembling a specimen is not sufficient evidence.

The numerical panels are ChAT, DAPI, GAD1, GAD65/67, GFAP, Iba1, MAP2, NDUFS1, NeuN, PV, SDHA, cFos, pTDP43, VGLUT2 and VGLUT3. The extracted ZIP uses `GAD65_67` for the Drive folder named `GAD65/67`.

## Identity and repeat handling

The matching key contains four bounding-box extrema, area, PLA intensity and minimum, maximum and median diameter. All nine values must match exactly within a verified physical section. `Object Id` changes across panels and cannot establish a cross-marker identity. The code does not use nearest-point matching or a fitted alignment to make a match succeed.

Sixteen PLA rows participate in nonunique full keys. The remaining **310,008 rows have keys occurring exactly once within their section**. Joint-marker filters use only these uniquely linked rows, with known flags for every selected marker. The sixteen rows remain as their own exported panel observations for independent single-marker calculations. They are not silently assigned to each other or converted to marker-negative objects.

| Export relationship | Primary selection | Evidence and limitation |
|---|---|---|
| ChAT 4978 versus 5403 | Keep 5403; 4978 audit-only | The historical interruption is documented; 4978's 5,994 PLA are an exact subset of 5403's 11,589 |
| VGLUT2 4991 versus 5404 | Keep 5404; 4991 audit-only | 4991's 14,748 PLA are an exact subset of 5404's 14,984; numerical subsetting does not establish why the export was repeated |

All exported files remain represented in the registry. Selecting a completed counterpart changes the export selection, not the number of biological replicates.

## Calculations and denominators

Let `n` be PLA count in one section-bin, `k` its marker-positive PLA count, `A_i` each PLA's full area, `O_i` its exported overlap area, `P_i` its exported overlap percentage, `N_m` the independent partner-marker object count and `L` the uniquely linked PLA with known selected-marker flags. Compute the statistic separately in each section before averaging defined section values equally by condition.

The following thirteen additions extend the preserved nineteen calculations. The registry is the executable definition shared with both calculation engines; this table explains its meaning.

| Added measurement | Formula within one section-bin | What it means |
|---|---|---|
| Associated PLA percentage | `100 × k / n` | Percent of PLA carrying the selected marker flag. The preserved fraction is `k/n` on a 0–1 scale |
| Total PLA–marker overlap area | `sum(O_i)` | Sum of overlapping portions of PLA objects, rather than their whole areas |
| Area-weighted overlap percentage | `100 × sum(O_i) / sum(A_i)` | Percent of summed PLA area overlapping the marker; larger objects contribute more area weight |
| Mean PLA overlap percentage | `mean(P_i)` over all PLA | Every PLA's exported percentage has equal weight |
| Median PLA overlap percentage | `median(P_i)` over all PLA | Middle exported object percentage, within a section-bin |
| Mean positive-PLA overlap percentage | `mean(P_i | marker flag=1)` | Average overlap extent among marker-positive PLA only |
| Median positive-PLA overlap percentage | `median(P_i | marker flag=1)` | Middle overlap extent among marker-positive PLA only |
| Partner-marker object count | `N_m` | Independent partner detections, not another count of PLA |
| Partner association percentage | `100 × PLA-positive partner objects / N_m` | Reverse-direction association with a different object denominator |
| Mean partner object area | `sum(partner areas) / N_m` | Size of the separately exported partner detections |
| Mean partner object intensity | `sum(partner intensities) / N_m` | Exported partner-row intensity; not the intensity at each PLA |
| Marker-combination count | Number of selected members of `L` | Joint association pattern among uniquely linked PLA only |
| Marker-combination fraction | Selected members of `L` divided by `size(L)` | Eligible linked population is the denominator; ambiguous/unknown rows stay excluded |

For an illustrative section-window with ten PLA, four marker-positive PLA, summed PLA area 5, whole area of positive PLA 3 and overlap area 1.5:

```text
Associated PLA fraction = 4/10 = 0.4
Associated PLA percentage = 100 × 4/10 = 40%
Positive-object area fraction = 3/5 = 0.6
Area-weighted overlap percentage = 100 × 1.5/5 = 30%
```

The 60% positive-object area fraction includes the whole area of objects with a positive flag; the 30% weighted overlap measures their overlapping portions. An average of individual overlap percentages can differ from both. Summed overlap is not a union tissue area, and summing across markers can count common regions repeatedly.

If six of thirty partner detections carry the PLA flag, the partner association is 20%. That 20% and the 40% PLA association above use different populations. Neither establishes binding or a cell identity. `Average Intensity` on a PLA row is PLA intensity; a partner-row intensity belongs to the partner population. Different stains and channels are not automatically on a comparable intensity scale, so partner-intensity maps use separate marker scales.

Counts and area sums have assumed empty-bin zeros. A missing export, invalid required value or unknown marker flag is not an empty biological observation. Means, medians and fractions without their required objects or positive denominators remain undefined. Condition means give each defined section equal weight and show the resulting section N from 0 to 3. A mean of three section medians is not a pooled-object median.

The contrasts remain `R−H`, `100×(R−H)/H` and `log2(R/H)`. Percent change requires a nonzero Homecage mean; log2 requires both means positive. No pseudocount fills undefined comparisons. The signed subtraction has the measurement's units; subtraction of percentages is in percentage points, distinct from relative percent change.

## Exact PLA detail and bounded partner detail

PLA calculations use the original full-precision midpoint coordinates. Selecting 100, 50, 25 or 10 export-unit bins actually changes object membership; it does not interpolate, smooth or sharpen a microscopy image. The application can choose coarser bins with a notice for an overly large requested window. Restrict the window to obtain finer calculated detail.

Partner detections are stored as **100-unit sufficient summaries**: object count, associated count, area/intensity sums and invalid-value counts for occupied cells. These retain the values needed for the four partner measurements without loading tens of millions of partner rows into the browser. A partner window expands to complete 100-unit cells and reports the effective bounds. There are no finer saved partner-object positions to invent.

Bins and selected windows use half-open upper bounds except at the recorded global final edge. This keeps a clicked bin's region calculation consistent with the map's membership. The same fixed reflection/translation matrices convert the selected aligned rectangle back to each section's native bounds; they are never refitted.

Maps retain the historical PLA/ChAT display domain and metric-independent footprint. That domain supplies visible context, including gaps, even where a statistic is undefined. It does not verify tissue coverage, infer anatomy or supply a new tissue mask. The bin tables retain numerical section information separately from plotted-domain decisions.

## Joint patterns and animal consistency

**All** requires every selected marker to be positive; **any** requires at least one. Explicit positive/negative requirements constrain the selected markers only. An omitted marker is unrestricted. The intersection chart uses exclusive binary patterns among the selected markers, not exclusive biological cell types. Up to four markers can be chosen to keep combinations interpretable.

The region table reports each animal-section's value, numerator, denominator, eligible count and unknown count, with condition means and defined N. Distributions show within-section object summaries. Leave-one-animal-out ranges describe sensitivity to omitting one animal; they are not confidence intervals or significance tests. No number of object rows or spatial bins increases the biological N beyond three per condition.

## Files and important functions

| File or selected output | Purpose and important code |
|---|---|
| [multimarker_data.py](../../comet_spatial/multimarker_data.py) | `build_multimarker` streams and verifies inputs. `read_panel` checks classes/source contents. `exact_key_indices` rejects changed PLA populations and quarantines duplicate keys. `panel_attributes` creates linked arrays and own-panel unlinked rows. `accumulate_partners` applies unchanged transforms and accumulates 100-unit statistics. `overlap_check` verifies exported percentages against overlap/area. `load_multimarker` verifies compressed and decompressed hashes before returning the selected cache |
| [build_multimarker_data.py](../../scripts/build_multimarker_data.py) | Command-line entry point accepting `--data-dir`; writes a separate immutable intake run |
| [multimarker_calculations.json](../../metadata/multimarker_calculations.json) | Shared 32-measurement label, unit, population, formula and empty-bin registry |
| [multimarker_measurements.py](../../comet_spatial/multimarker_measurements.py) | Python `calculate` builds section-bin statistics and equal condition means. `region` computes directly within a coordinate window, distributions, native bounds and leave-one-out sensitivity. `display_mask` carries historical context into the selected grid |
| [comet_multimarker_engine.js](../../scripts/comet_multimarker_engine.js) | Browser counterpart of the same calculation rules; exposes `calculate`, `region`, comparison and display-mask functions |
| [comet_multimarker_explorer.html](../../scripts/comet_multimarker_explorer.html) | Fourth-tab controls and map/table layout, inserted into the existing page |
| [comet_multimarker_ui.js](../../scripts/comet_multimarker_ui.js) | Decodes the measured-data bundle, connects controls to the engine, renders linked Plotly views and manages region/combination downloads |
| [build_multimarker_report.py](../../scripts/build_multimarker_report.py) | Reuses the intake cache to save section/condition summaries, selected numerical maps, joint-pattern examples and representative high-resolution atlases |
| [build_comet_core_explorer.py](../../scripts/build_comet_core_explorer.py) | Preserves original views and builds self-contained `index.html`, optional `index-local.html` and its local gzip sidecar |
| [test_multimarker_data.py](../../tests/test_multimarker_data.py) | Exact-key collisions, subset multiplicity, unknown values, overlap denominators, transformed sparse partner summaries and grid boundaries |
| [test_multimarker_measurements.py](../../tests/test_multimarker_measurements.py) | Formula, denominator, missing-value, cohort, Python/browser agreement, region-boundary and joint-selection checks |
| [outputs/multimarker/latest_run.json](../../outputs/multimarker/latest_run.json) | Selects `dataset.json.gz`; source registry, 180-row availability matrix and intake validation live in its immutable run |
| [outputs/multimarker_report/latest_run.json](../../outputs/multimarker_report/latest_run.json) | Selects saved report, tables, NPZ matrices and PNG/SVG figures |

Source paths, hashes, transforms, jobs and selection evidence are recorded in the registry. Acquisition/channel aliases distinguish the fifteen supplied numerical panels from additional targets documented only in the first acquisition report. Those acquisition-only targets have no fabricated numerical maps.

## Opening rebuilding and exporting

For a new Git download, extract the repository ZIP, then extract [`outputs/app/COMET_Explorer.zip`](../../outputs/app/COMET_Explorer.zip) and open its `index.html`. The Mac launcher verifies and extracts the app automatically when missing. An existing local `outputs/app/index.html` can be opened directly. See the [current viewing and update instructions](../../README.md#open-the-app--no-installation).

The app ZIP is about 75 MiB and restores the complete self-contained HTML, about 161 MiB. It contains the original views plus the compressed multi-marker bundle and needs time to decode on first opening. Viewing requires a modern browser, not Python, raw CSVs or internet. Packaging changes neither measurements nor visual detail. The public app and selected results include derived measurements, object coordinates and figures; raw input folders and source download archives remain ignored.

An optional **locally built** smaller HTML edition uses `index-local.html` plus `multimarker_data.json.gz`. These files are generated by the app builder and are not required Git-download files. Keep them together and serve that folder with:

```bash
python scripts/serve_app.py
```

Then open `http://127.0.0.1:8050/index-local.html`. The server serves saved files on that computer only; it does not rerun calculations or publish data. The regular `index.html` remains the direct-file option.

From the analysis environment, regenerate the new intake only when necessary:

```bash
python scripts/build_multimarker_data.py --data-dir "/path/to/drive_import_2026-11-29/Data"
python scripts/build_multimarker_report.py
python scripts/build_comet_core_explorer.py
python scripts/build_app_bundle.py
```

The last command refreshes the compressed app and its verification manifest after the HTML build. It does not run the analysis or collect source input files. The [distribution workflow](diagrams/distribution_flow.svg) shows the boundary between ignored raw inputs, public derived results and local viewing.

The main notebook can be executed with `python scripts/execute_notebook.py TDP43_COMET_analysis.ipynb` when its selected caches are available. Opening saved notebook outputs requires no rerun. Legacy source recount commands and historical numerical runs remain documented in the [README](../../README.md#recount-the-original-csvs).

PNG downloads stay fixed at 8000 pixels wide; app SVG exports retain scalable geometry. More export pixels do not add spatial evidence. Choose a genuinely finer calculated PLA grid and a useful window before exporting. Retain the map's statistic, marker/combination rule, bins and section table with the figure.

## Scientific limits

The new panels describe exported spatial signal associations and object measurements. They do not establish tissue presence, cell identity, assay specificity, physical binding, calibrated abundance, validated anatomical hotspots or a causal exercise effect. Original microscopy pixels could not be previewed in Drive; no segmentation-quality review is claimed. Acquisition metadata from the first collection does not automatically establish calibration or matching processing for all images.

These are 2D bounding-box midpoint reconstructions with fixed exploratory alignment, uncertain tissue coverage and no inferred physical Z. Masks, scale bars and serial 3D reconstruction are not prerequisites for the scientist-authorized exploratory comparison. No data or expanded results are published merely by building the local app.
