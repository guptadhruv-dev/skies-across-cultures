# Skies Across Cultures

Interactive visualizations of constellation line systems across world sky cultures. 

This project compares how different cultures select, connect, and interpret stars in the night sky. The final version includes both earlier Stellarium-based visualizations and a new **Phase 3 Whole Sky Overlay** that plots constellation lines from multiple cultures on the same fixed RA/Dec star field.

## Project Focus

The main updated visualization is:

```text
Phase3-WholeSky.html
```

It shows:

- HYG HIP stars to magnitude 6.5 at their true RA/Dec sky positions
- constellation lines from Stellarium sky cultures
- constellation lines and metadata from Doina Bucur's scholarly `constellation-lines` dataset
- shared stars highlighted in gold when selected by two or more cultures
- semantic, period, place, phylogeny, source, and licence metadata where available
- presets for comparing selected traditions and regions of the sky

The earlier Phase 2 visualizations remain included as supporting views.

---

## Project Structure

Expected working folder after setup:

```text
Skies Across Cultures/
├── README.md
│
├── Phase1-ExtractData.py
├── Phase1-Visualizations.ipynb
│
├── Phase2-ExtractData.py
├── Phase2-WorldMap.html
├── Phase2-StarHeatmap.html
├── Phase2-OverlayNetwork.html
├── Phase2-SimilarityMatrix.html
│
├── Phase3-ExtractData.py
├── Phase3-WholeSky.html
│
├── data/
│   ├── viz_data_v1.json        
│   ├── viz_data_v2.json        
│   └── sky_data.json      
```

---

## Data Sources

This project uses three external data sources:

1. **Stellarium Sky Cultures**
  [https://github.com/Stellarium/stellarium-skycultures](https://github.com/Stellarium/stellarium-skycultures)
2. **Doina Bucur's constellation-lines dataset**
  [https://github.com/doinab/constellation-lines](https://github.com/doinab/constellation-lines)
3. **HYG Star Database**
  [https://github.com/astronexus/HYG-Database](https://github.com/astronexus/HYG-Database)

The final Phase 3 visualization combines all three:

- Stellarium provides many sky-culture constellation line systems using HIP star IDs.
- Bucur's dataset provides scholarly constellation line data with semantics, period, place, phylogeny, sources, and licence metadata.
- HYG maps HIP/Bayer/HD identifiers to RA/Dec coordinates and star magnitudes.

---

## Setup From Scratch

### Prerequisites

- Python 3
- (Optional) `pip` if you want to run the notebook / Phase 2 tooling

### 1) Clone external data repositories

Run these from the project root:

```bash
git clone https://github.com/astronexus/HYG-Database.git
git clone https://github.com/Stellarium/stellarium-skycultures.git
git clone https://github.com/doinab/constellation-lines.git
```

These three repositories are treated as external inputs and are intentionally not committed in this repo.

Expected external folders:

```text
HYG-Database/
stellarium-skycultures/
constellation-lines/
```

### 2) Install Python requirements

The Phase 3 extractor uses only Python standard-library modules.

For the notebook and some earlier visualizations, install:

```bash
pip install pandas plotly jupyter
```

If your environment already has these, this step can be skipped.

### 3) Generate Data Files

#### Phase 2 data

Run:

```bash
python Phase2-ExtractData.py
```

This generates:

```text
data/viz_data_v2.json
```

Used by:

```text
Phase2-WorldMap.html
Phase2-StarHeatmap.html
Phase2-OverlayNetwork.html
Phase2-SimilarityMatrix.html
```

#### Phase 3 Whole-Sky Data

Run:

```bash
python Phase3-ExtractData.py \
  --stellarium ./stellarium-skycultures \
  --doinab ./constellation-lines \
  --hyg ./HYG-Database \
  --out ./data/sky_data.json
```

This generates:

```text
data/sky_data.json
```

This file is used by:

```text
Phase3-WholeSky.html
```

A successful run should produce:

```text
74 cultures total
34 Stellarium + 40 Bucur
~8,870 HYG HIP background stars to magnitude 6.5
Bucur unresolved stars around 4.2%
```

---

## Run the Interactive Visualizations

Because the HTML files load JSON with `fetch()`, open them through a local server instead of double-clicking them.

From the project root:

```bash
python -m http.server 8000
```

Then open:

```text
http://localhost:8000/Phase3-WholeSky.html
```

For Phase 2 visualizations:

```text
http://localhost:8000/Phase2-WorldMap.html
http://localhost:8000/Phase2-StarHeatmap.html
http://localhost:8000/Phase2-OverlayNetwork.html
http://localhost:8000/Phase2-SimilarityMatrix.html
```

---

## Phase 3 Whole-Sky Overlay

### What it shows

`Phase3-WholeSky.html` overlays cultural constellation line systems on a fixed celestial coordinate field.

The visualization separates:

- **sky as observed**: HYG HIP stars to magnitude 6.5
- **sky as interpreted**: constellation lines drawn by different cultures

Gold stars represent shared astronomical anchors used by two or more selected cultures.

### Built-in Presets

The sidebar includes three presets:

1. **Western · Chinese · Navajo**
  Full-sky default view comparing three culturally distinct sky traditions.
2. **Huave · Western — Scorpius**
  Zooms into Scorpius to show a shared sky region and similar scorpion interpretation.
3. **IAU (Bucur) · Western — Orion**
  Compares Bucur's IAU/standard dataset representation with Stellarium's Western sky culture around Orion.

### Tooltip Metadata

Hovering over constellation lines can show:

- culture name
- constellation name
- semantic tags
- period
- place
- phylogeny
- source references
- licence
- shared-star count

---

## Extraction Details

### Identifier mapping

The Phase 3 extractor resolves star identifiers from multiple sources:

- HIP IDs from Stellarium
- SIMBAD-style identifiers from Bucur JSON files
- Bayer/Flamsteed-style labels
- HD IDs
- binary component suffixes such as `A` and `B`
- special cases such as `mu.01`, `nu.`, `pi.`, and zero-padded superscripts

The output includes unresolved-star diagnostics so unresolved identifiers are transparent.

### Segment safety

If a constellation line segment contains an unresolved star, the extractor breaks the segment at that point.

Example:

```text
A → unresolved → C → D
```

becomes:

```text
C → D
```

It does **not** create a false bridge:

```text
A → C
```

This avoids inventing constellation geometry not present in the source data.

---

## Generated Files

The following files are generated by the extraction scripts and are intentionally committed in this repository so the visualizations can be opened immediately:

```text
data/viz_data_v1.json
data/viz_data_v2.json
data/sky_data.json
```

If you want to regenerate them, use the extraction scripts described above (Phase 2 / Phase 3).

---

## References

- Doina Bucur. *The network signature of constellation line figures*. PLOS ONE, 2022.
- Doina Bucur. *Parallels in the symbolism of star constellations*. arXiv:2306.17573v3, 2024.
- Stellarium Sky Cultures: [https://github.com/Stellarium/stellarium-skycultures](https://github.com/Stellarium/stellarium-skycultures)
- Bucur constellation-lines dataset: [https://github.com/doinab/constellation-lines](https://github.com/doinab/constellation-lines)
- HYG Star Database: [https://github.com/astronexus/HYG-Database](https://github.com/astronexus/HYG-Database)
- Stellarium software project: [https://stellarium.org/](https://stellarium.org/)

---

## Notes for Reproducibility

To reproduce the Phase 3 visualization:

1. Clone the three external data repositories.
2. Run `Phase3-ExtractData.py`.
3. Serve the folder locally with `python -m http.server 8000`.
4. Open `http://localhost:8000/Phase3-WholeSky.html`.