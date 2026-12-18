# MicroStructAI Essentials 2.3

A guided research interface with its own deployment and a frozen copy of the MicroStructAI v5.2 analysis code. This repository is independent of the existing apps.

Nine tools offer Basic and Advanced views. Switch to Advanced for extra metrics, distributions, per-frame flags and descriptive Pearson correlations. PDF reports, Excel workbooks and CSV tables are generated in memory.

Use **Samples** for worked examples or [download the complete collection](web/Samples.zip). Use **Analyze** to process your own files. The **Guide** explains the terms and quality checks.

| Tool | Input |
| --- | --- |
| Single cell | One centred 96 × 96 grayscale DPC crop or an isolated light or dark cell |
| Image structure | One 8-bit grayscale or RGB image up to one million pixels and 8 MiB |
| Compare masks | One original with a hand-drawn reference or two aligned binary masks up to one million pixels and 8 MiB each |
| Dynamic deformation | One image, 3–100 numbered frames or a constant-rate clip. Bright or dark cell tracking starts near the centre. Centred DPC images and supplied masks are also supported. |
| Camera scale | CSV with at least two stage micrometer measurements per axis. Use the same acquisition settings. |
| Camera settings | Complete positive control and optional negative control. Use numbered PNG frames and compare 2–12 candidates. |
| Response time | 5–200 ordered CSV rows starting at zero seconds with an explicit validity flag. Declare the baseline and event. |
| Image quality | Single 8-bit image for exposure and contrast screening. |
| RBC aggregation | A still image, 2–200 ordered images or constant-rate MP4, MOV or AVI, 2–200 frames, up to 32 MiB and 16 million decoded channel pixels |

Uploads go to the server for analysis. Only use authorised, de-identified research files. The app does not intentionally archive uploaded files. Download results before leaving. Visual review is required for new single-cell and structure measurements. Worked examples retain the 2.1 baseline. Editor examples run live on the new interface. Scores can be withheld when quality checks fail. This software is for research and teaching only.

## Samples and attribution

The eight cell images are original-scale grayscale crops with renamed files from [Shrestha et al., erythroSight (2024), FRDR](https://doi.org/10.20383/103.0916), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The other images and recording are synthetic. See the [sample guide](web/Samples/Read%20me.txt) for details.

## Interpretation and checks

White shows the selected mask. RBCA offers central gap analysis and full-field cell detection. Cell detection reports connected regions. Touching cells may merge, and edge fragments can inflate counts. Within-recording indices are exploratory. Quality exclusions remain missing. Shape change alone cannot establish mechanical stiffness. The synthetic timing curve has an event at 5 s and an event-relative half-time of 12.5 s. Correlations reuse frames and may share inputs. They do not establish independent effects. A negative-control false positive blocks the research preset. Test presets on independent recordings and never transfer synthetic settings to a real camera.

## Editing and tracking

Use the brush or eraser on the orange outline. Apply the sensitivity slider to grow or shrink the mask by a selected number of pixel steps. Approve each frame and sign the review. The workbook and mask ZIP include review history. Edits to gap masks switch that entire run to geometry, withholding automated scores and timing. Calibration tools retain independent controls.

The light and dark detectors use a smoothed brightness threshold and a minimum area of 16 pixels (40 in Image structure). The tracker chooses the component nearest the centre, then uses predicted position and area. It warns on ambiguous or missing matches. Manual corrections apply per frame. Exclude uncertain identities to leave gaps. Inputs for analysis should be at most one megapixel per image and 16 million channel pixels per recording. A single cell mask supports up to 200,000 selected pixels.

Run `python checks.py`, `python image_tests.py` and `python studio_tests.py` for offline acceptance. All teachable files are supplied in the sample ZIP.

## RBCA in Essentials 2.3

Choose Aggregates only when individual cells are visible. Enter a representative isolated-cell diameter from the same unscaled field. Otsu thresholding separates the foreground. Distance peaks seed [marker-based watershed](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_watershed.html) within each connected region. The original component defines contact. Each accepted group of two or more contributes to the count and size statistics. Counts do not establish physical binding. Repeated frames are not independent samples.

The exploratory filters omit border groups and groups containing a fragment outside 0.30–1.80 times nominal cell area. More than 62% foreground or more than 28% unresolved foreground area withholds counts. These thresholds have no clinical validation. The editor previews the first split and recomputes labels after changes. Download the workbook or mask ZIP for individual objects.

Gap analysis supports the original processed grayscale and legacy raw crop. Aggregate analysis adds a local illumination correction. Use Field texture on unresolved dense fields. It reports contrast and spatial correlation in pixels without producing cell counts. Browser compaction for 640 × 480 PNGs converts the central 70% of each dimension to grayscale before sending the crops to Streamlit. Only upload authorized, de-identified material.

Run `python aggregate_tests.py` for the extra acceptance suite. The Groups fixture contains nine synthetic discs sampled at 2 fps.

## Deployment

Streamlit Community Cloud uses the main branch and app.py. Use Python 3.13 and the pinned dependencies in requirements.txt. The app verifies the scientific files against VENDOR_MANIFEST.json on startup.
