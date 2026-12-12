# Skies across cultures

People everywhere look up at the same stars and draw different pictures. This project puts 74 sets of constellations from around the world on one interactive map, so you can see where they agree.

**[Open the sky map](https://guptadhruv-dev.github.io/skies-across-cultures/whole_sky.html)**

## What you can explore

| Page | What it shows |
|---|---|
| [Whole sky](https://guptadhruv-dev.github.io/skies-across-cultures/whole_sky.html) | Constellation lines from the cultures you pick, drawn over 8,870 real stars. Stars used by two or more of them turn gold |
| [World map](https://guptadhruv-dev.github.io/skies-across-cultures/world_map.html) | Where each sky culture comes from |
| [Star heatmap](https://guptadhruv-dev.github.io/skies-across-cultures/star_heatmap.html) | Which stars each culture uses |
| [Overlay network](https://guptadhruv-dev.github.io/skies-across-cultures/overlay_network.html) | The same stars joined up in different ways |
| [Similarity matrix](https://guptadhruv-dev.github.io/skies-across-cultures/similarity_matrix.html) | Which cultures draw the most alike skies |

The whole sky page covers all 74 sets. The other four cover the 34 from Stellarium.

## Run it on your computer

```bash
git clone https://github.com/guptadhruv-dev/skies-across-cultures.git
cd skies-across-cultures
python3 -m http.server 8000
```

Then open <http://localhost:8000/whole_sky.html>.

## Rebuild the data

The scripts use only Python's standard library. Download the three sources into this folder, then run both scripts:

```bash
git clone https://github.com/Stellarium/stellarium-skycultures.git
git clone https://github.com/doinab/constellation-lines.git
git clone https://github.com/astronexus/HYG-Database.git

python3 scripts/extract_sky_data.py
python3 scripts/extract_overview_data.py
```

The first script writes `data/sky_data.json`, which the whole sky page loads. The second writes `data/overview_data.json`. The other four pages have their data built in, so they don't change when you run it.

## Sources

- [Stellarium sky cultures](https://github.com/Stellarium/stellarium-skycultures): constellation lines for 34 cultures
- [Doina Bucur's constellation-lines](https://github.com/doinab/constellation-lines): 40 more, with the meaning, period and origin of each
- [HYG star database](https://github.com/astronexus/HYG-Database): star positions and brightness

Each source has its own license. Check it before you reuse the data.
