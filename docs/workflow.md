# Experiment-to-results workflow

Current authority: [the 14 November scientist clarification](scientist_clarifications_2026-11-14.md). Average all three sections per condition, include empty section-bins as zero for counts and sums, and label coverage uncertain. Required-object statistics average only defined section values and report their section N. The selected cohort and fixed alignment are established; no further asset requests block this workflow.

![Current fifteen-panel analysis from source checks to the four app views](appendix/diagrams/current_analysis_flow.svg)

The current diagram covers all fifteen panels, 32 measurements, exact marker linkage and the four interactive views. The retained Mermaid below describes the baseline PLA-count branch; it remains useful for understanding the original three-section estimator.

```mermaid
flowchart TD
    A[Six animals: twelve completed sections] --> B[Verify raw identities and hashes; use 5403 instead of interrupted 4978]
    B --> C[Bounding-box midpoint positions]
    D[Unchanged saved alignment] --> E[Apply recorded section transforms once]
    C --> E
    E --> F[Same aligned extent; grids 1000, 500, 250, 100]
    F --> G[Exact per-section PLA and ChAT counts; validated immutable cache]
    P[14 November policy: empty section-bins count zero] --> H[Condition mean: sum all three PLA section counts divided by 3]
    G --> H
    H --> I[Separate HK1 and PFKP Running minus Homecage differences]
    G --> K[Observed PLA or ChAT section N: diagnostic only]
    D --> L[Reproduce saved alignment check; 2D section review]
    E --> M[All 310,024 PLA midpoint positions with source provenance]
    H --> N[Main notebook and offline Plotly app]
    I --> N
    K --> N
    L --> N
    M --> N
    I --> O[600-DPI PNG and SVG exports; 100 and 250-unit figures]
    H --> O
    N --> Q[Inspect individual animal sections; coverage uncertain]
    O --> Q
```

The default Differences view uses **Finest available · automatic**: the whole-field saved grid is 100 export units, with genuine local rebinning down to 1 as the window narrows. Fixed 100/250/500/1,000 choices are available only in its measurement controls and also govern its detailed window/exports. Alignment and observed support keep the finest saved grid independently; the fifteen-marker atlas always selects supported automatic detail. Partner and PLA-or-ChAT support summaries retain their measured 100-unit limits. Each raw object enters one section-bin without sampling, new registration, smoothing or interpolation. The same animals occur in both arms, so HK1 and PFKP are processed separately rather than counted as independent animal replications.

The numerical mean always divides by three. A section with no detected PLA in a bin contributes zero whether or not ChAT objects are present. Observed-object N cannot change that denominator. Each arm's plots show the union of bins with any observed PLA/ChAT objects across its six sections; outside that display domain the plots are blank, while full-grid arithmetic values remain saved. Neither the display domain nor an N of three verifies tissue coverage.

The current presentation is 2D. Physical-distance labels and scale bars are omitted. Earlier observed-N means and the original strict-mask PDF specification remain historical provenance; their former input requests are not current gates. The original PDF's mask requirement (p. 1, sections 3-4) is not claimed to have been satisfied by the mask-free current analysis. See [methods](exploratory_methods.md), [derived dictionary](derived_data_dictionary.md) and [rerun instructions](../README.md).

## Current Git distribution and viewing route

![Code, selected derived caches, app bundling and raw-input boundary](appendix/diagrams/distribution_flow.svg)

After an app build, `python scripts/build_app_bundle.py` refreshes `outputs/app/COMET_Explorer.zip` and its verification information. Git carries that complete compressed app rather than the loose 161-MiB HTML. Download/extract the repository ZIP, extract the app ZIP, then open `index.html`; the Mac launcher handles extraction automatically and opens it directly. The optional local Python server can also restore a missing app before serving it.

Raw source exports, download archives and microscopy inputs remain under ignored local folders such as `data/`. Selected derived measurements, coordinates, caches, figures and the executed report are intentionally public. The archive preserves the full 15-panel/32-calculation Explorer; light/dark mode and simplified controls do not alter the scientific calculations or palettes. The baseline count flow above remains valid for its stated outcome; the [multi-marker workflow](multimarker_explorer.md#data-to-app-workflow) supplies the additional marker and linkage branch.
