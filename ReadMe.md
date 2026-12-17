# A Spatial and Functional Analysis of Electric Vehicle Charging Infrastructure: A Case Study of Styria

Mid Term Project for the course GIS analysis techniques 2 at the University of Graz

**Group 1:** Matthias Gosch, Ivan Ivanovic, Lorenz Müller, Lea Pietrek

## Abstract

This project analyses the spatial distribution and functional integration of public electric vehicle charging infrastructure in Styria, Austria. It adapts the methodology of Silvestri & Longo (2026), originally applied to Lombardy, Italy. We combine charging point data with administrative boundaries, population figures, the major road network and points of interest (hospitals, clinics, universities) to examine:

- the relationship between municipal population and number of charging stations
- the distribution of charging stations by power class
- the proximity of charging stations to different road categories
- station counts and densities on an H3 hexagonal grid (resolution 7, approx. 5 km² per cell)
- a road- and POI-based score for each station, used to identify potentially underserved areas

The score is a comparative heuristic and not an absolute measure of infrastructure adequacy.

## Repository structure

```
.
├── README.md
├── pyproject.toml
├── src/
│   └── main.py                  # marimo notebook with the full analysis
├── data/
│   ├── Ladepunktdaten.xlsx      # charging points
│   ├── gemeinden.CSV            # population per municipality
│   ├── municipalites.geojson    # municipal boundaries
│   ├── streets.geojson          # major road network
│   ├── hospital.geojson         # POIs
│   ├── clinic.geojson
│   └── university.geojson
└── output/                      # exported figures
```

## Data sources

| Dataset | File | Source |
|---|---|---|
| Charging points | `Ladepunktdaten.xlsx` | [ladestellen.at](https://www.ladestellen.at/#/electric) |
| Population | `gemeinden.CSV` | [Land Steiermark, 2026](https://www.landesentwicklung.steiermark.at/cms/beitrag/12651292/142970621/) |
| Municipal boundaries | `municipalites.geojson` | OpenStreetMap via [Overpass Turbo](https://overpass-turbo.eu/) |
| Road network | `streets.geojson` | OpenStreetMap via [Geofabrik](https://www.geofabrik.de/) (16.11.2026), processed in QGIS |
| Hospitals, clinics, universities | `*.geojson` | OpenStreetMap via [OSMnx](https://osmnx.readthedocs.io/) |
| State boundary | loaded at runtime | OpenStreetMap / Nominatim via OSMnx |

Due to OSM-API Timeouts, the download of certain datasets (.json) from:
https://share.uni-graz.at/?s=download&token=adbad18b-7d5a-4ccd-b962-463fd05e91c9
(valid until 06.01.2027) is neccessary. Download the data and paste them into /data folder

## Hardware and environment requirements

- Windows, macOS or Linux
- Python 3.11 or newer
- Internet connection (the Styrian boundary is geocoded at runtime)
- Dependencies are defined in `pyproject.toml`. Main packages: marimo, geopandas, osmnx, h3 (v4), pandas, numpy, scipy, shapely, matplotlib, seaborn, plotly, scikit-learn, openpyxl

## Setup

[uv](https://docs.astral.sh/uv/) (recommended)**

```bash
git clone <repository-url>
cd <repository-folder>
uv sync
```

## Running the code

Run all commands **from the repository root**, as data and output paths are relative to it. With option B, omit the `uv run` prefix.

Open the notebook interactively:

```bash
uv run marimo edit src/main.py
```

Open it as a read-only app:

```bash
uv run marimo run src/main.py
```

Execute it as a script:

```bash
uv run python src/main.py
```

## Workflow and outputs

| Step | Notebook section | Result |
|---|---|---|
| 1 | Data Acquisition | Loaded, cleaned and projected layers |
| 2 | First overview | Overview map, saved as `output/overview_map.png` |
| 3 | Statistical Analysis | Population vs. stations scatter plot, power class bar chart |
| 4 | Spatial Analysis | Distances to road categories, highway proximity curve |
| 5 | Hexagon grid | `output/roads_h3_grid.png`, `output/charging_distribution.png` |
| 6 | Scoring System | POI distances, scores per hexagon, underserved zones |

Figures without a file name in the table are displayed inline in the notebook.

## Reference

Silvestri, F., & Longo, M. (2026). *A Spatial and Functional Analysis of Electric Vehicle Charging Infrastructure: A Case Study of Lombardy.*


