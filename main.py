import marimo

__generated_with = "0.24.2"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # A Spatial and Functional Analysis of Electric Vehicle Charging Infrastructure: A Case Study of Styria
    Inspired by A Spatial and Functional Analysis of Electric Vehicle Charging Infrastructure: A Case Study of Lombardy (FEDERICO SILVESTRI AND MICHELA LONGO, 2026)
    ### GROUP 1: Matthias Gosch, Ivan Ivanovic, Lorenz Müller, Lea Pietrek
    """)
    return


@app.cell
def _():
    import osmnx as ox
    import marimo as mo
    import openpyxl
    import pandas as pd
    import geopandas as gpd
    import numpy as np
    import h3
    import plotly.express as px
    import os
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from sklearn.cluster import DBSCAN
    from shapely.geometry import Polygon, box, MultiPoint
    from pathlib import Path
    from urllib.parse import urlencode
    from urllib.request import urlopen
    from datetime import datetime, timezone
    import seaborn as sns

    return Line2D, Polygon, gpd, h3, mo, np, os, ox, pd, plt, sns


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Data Acquisition
    ### Boundary of Styria
    """)
    return


@app.cell
def _(ox):
    boundary = ox.geocode_to_gdf("Steiermark, Austria")
    return (boundary,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Charging Stations

    https://www.ladestellen.at/#/electric
    """)
    return


@app.cell
def _(boundary, gpd, pd):
    stations = pd.read_excel(
        "data/Ladepunktdaten.xlsx",
        engine="openpyxl"
    )
    charging_stations = gpd.GeoDataFrame(stations, geometry=gpd.points_from_xy(stations.Longitude, stations.Latitude), crs="EPSG:4326")
    steiermark_boundary = boundary.geometry.union_all()
    charging_stations = charging_stations[
        charging_stations.geometry.within(steiermark_boundary)
    ].copy()

    print(f"Charging stations inside Styria: {len(charging_stations)}")
    charging_stations
    return (charging_stations,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Points of Interests (POI)
    """)
    return


@app.cell
def _(os, ox):
    def get_POI(amenity, boundary):
        tags = {"amenity": amenity}
        gdf = ox.features_from_polygon(
            boundary,
            tags
        )
        os.makedirs("data", exist_ok=True)
        # Save as GeoPackage
        filepath = f"data/{amenity}.geojson"
        gdf.to_file(filepath, driver="GeoJSON")

        print(f"Saved {len(gdf)} {amenity} features to {filepath}")

        return gdf

    return


@app.cell
def _():
    #hospitals = get_POI("hospital", steiermark_boundary)
    #clinics = get_POI("clinic", steiermark_boundary)
    #universities = get_POI("university", steiermark_boundary)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    POIs have been retrieved in the first place via osmnx in the first place.
    For better reproducilbility the layers have been stored as .geojson and loaded into the script locally.
    """)
    return


@app.cell
def _(gpd):
    hospitals = gpd.read_file("data/hospital.geojson")
    clinics = gpd.read_file("data/clinic.geojson")
    universities = gpd.read_file("data/university.geojson")
    return clinics, hospitals, universities


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Municipalities of Styria
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Municipalities have been searched via OverPass Turbo Wizard in the internet due to restrictions and timeout from osmnx as well as osm query.
    """)
    return


@app.cell
def _(gpd, pd):
    municipalities = gpd.read_file("data/municipalites.geojson")
    mask = municipalities["admin_level"] == "9"

    # Dissolve all admin_level 9 features
    merged = municipalities.loc[mask].dissolve()

    # Set the attributes of the merged feature
    merged["admin_level"] = "8"
    merged["name"] = "Graz"
    merged["ref:at:gkz"] = "60101"

    # Combine with all remaining features
    municipalities = gpd.GeoDataFrame(
        pd.concat([
            municipalities.loc[~mask],
            merged
        ], ignore_index=True),
        crs=municipalities.crs
    )
    municipalities = municipalities[
        municipalities["type"] == "boundary"
    ].copy()
    municipalities = municipalities[["name", "ref:at:gkz", "geometry"]].copy()
    municipalities.rename(columns={"ref:at:gkz": "gkz"}, inplace=True)
    municipalities
    return (municipalities,)


@app.cell
def _(mo):
    mo.md(r"""
    ### Pop data
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Population data were retrieved from offical sources. (Source: Land Steiermark, 2026 https://www.landesentwicklung.steiermark.at/cms/beitrag/12651292/142970621/)
    """)
    return


@app.cell
def _(pd):
    pop_data = pd.read_csv("data/gemeinden.CSV", sep=";", encoding="cp1252", skiprows=9, names=["gkz", "name", "population"])
    pop_data.rename(columns={"0": "gkz", "1":"municipality","2":"population"}, inplace=True)
    pop_data.dropna(subset=["gkz"], inplace=True)
    pop_data["gkz"] = pop_data["gkz"].astype(str).str.split('.').str[0]
    pop_data
    return (pop_data,)


@app.cell
def _(municipalities, pop_data):
    cities = municipalities.merge(pop_data[["gkz", "population"]], on="gkz", how="left") # joined administrative boundaries with population data
    cities
    return (cities,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Street Network of Styria
    Retrieved via geofabrik.de (16.11.2026 & processed in QGIS), Overpass-Query couldn't handle the request
    """)
    return


@app.cell
def _():
    '''
    # OSMnx settings
    ox.settings.requests_timeout = 800
    ox.settings.overpass_url = "https://overpass.private.coffee/api"

    # Define road filter
    cf = '["highway"~"motorway|trunk|primary|secondary"]'

    # Create output directory
    os.makedirs("data/output", exist_ok=True)

    # Download road network for Styria
    G = ox.graph_from_place(
        "Steiermark, Austria",
        network_type="drive",
        custom_filter=cf,
        simplify=True
    )

    # Save graph
    ox.save_graphml(
        G,
        filepath="data/output/styria.graphml"
    )
    '''
    return


@app.cell
def _(gpd):
    streets = gpd.read_file("data\streets.geojson")
    return (streets,)


@app.cell
def _(boundary):
    CRS = boundary.estimate_utm_crs()
    print(f"Estimated UTM CRS for all: {CRS}")
    return (CRS,)


@app.function
def project_to_utm(gdf, crs):
    """ Procection to set CRS"""
    return gdf.to_crs(crs)


@app.cell
def _(
    CRS,
    boundary,
    charging_stations,
    cities,
    clinics,
    hospitals,
    streets,
    universities,
):
    boundary_utm = project_to_utm(boundary, CRS)
    streets_utm = project_to_utm(streets, CRS)
    charging_stations_utm = project_to_utm(charging_stations, CRS)
    universities_utm = project_to_utm(universities, CRS)
    clinics_utm = project_to_utm(clinics, CRS)
    hospitals_utm = project_to_utm(hospitals, CRS)
    cities_utm = project_to_utm(cities, CRS)
    return (
        boundary_utm,
        charging_stations_utm,
        cities_utm,
        clinics_utm,
        hospitals_utm,
        streets_utm,
        universities_utm,
    )


@app.cell
def _(
    boundary_utm,
    charging_stations_utm,
    cities_utm,
    clinics_utm,
    hospitals_utm,
    streets_utm,
    universities_utm,
):
    print(f" CRS of boundary:", boundary_utm.crs)
    print(f" CRS of charging stations:", charging_stations_utm.crs)
    print(f" CRS of hospitals:", hospitals_utm.crs)
    print(f" CRS of clinics:", clinics_utm.crs)
    print(f" CRS of universities:", universities_utm.crs)
    print(f" CRS of streets:", streets_utm.crs)
    print(f" CRS of cities:", cities_utm.crs)
    return


@app.cell
def _(CRS, clinics_utm, gpd, hospitals_utm, pd, universities_utm):
    pois_utm = gpd.GeoDataFrame(
        pd.concat([universities_utm, clinics_utm, hospitals_utm], ignore_index=True),
        crs=CRS
    )
    print(f" CRS of POIs:", pois_utm.crs)
    return (pois_utm,)


@app.cell
def _(pois_utm):
    pois_centroids = pois_utm.copy()

    pois_centroids.geometry = pois_utm.geometry.centroid
    return (pois_centroids,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### First overview
    """)
    return


@app.cell
def _(
    boundary_utm,
    charging_stations_utm,
    cities_utm,
    plt,
    pois_centroids,
    streets_utm,
):
    fig, axis = plt.subplots(figsize=(20, 20))

    # Plot boundary
    boundary_utm.plot(
        ax=axis,
        facecolor="none",
        edgecolor="black",
        zorder=1
    )

    cities_utm.plot(
        ax=axis,
        facecolor="none",
        edgecolor="black",
        linewidth=0.5,
        zorder=2
    )

    # Define road classes
    road_classes = {
        "Highways": ["motorway", "motorway_link"],
        "Trunks": ["trunk", "trunk_link"],
        "Primary roads": ["primary", "primary_link"],
        "Secondary roads": ["secondary", "secondary_link"]
    }

    # Define colours and line widths
    road_styles = {
        "Highways": {"color": "red", "linewidth": 2},
        "Trunks": {"color": "orange", "linewidth": 1.5},
        "Primary roads": {"color": "gold", "linewidth": 1},
        "Secondary roads": {"color": "grey", "linewidth": 0.5}
    }

    # Plot roads
    for road, types in road_classes.items():
        streets_utm[streets_utm["fclass"].isin(types)].plot(
            ax=axis,
            label=road,
            zorder=3,
            alpha=0.7,
            **road_styles[road]
        )

    # Plot POIs
    pois_centroids.plot(
        ax=axis,
        markersize=8,
        color="blue",
        edgecolor="black",
        linewidth=0.3,
        label="POIs",
        zorder=4
    )

    # Plot charging stations
    charging_stations_utm.plot(
        ax=axis,
        markersize=10,
        color="red",
        edgecolor="black",
        label="Charging Stations",
        alpha=0.8,
        zorder=5
    )


    # Formatting
    axis.legend(loc="best", fontsize=12)
    axis.set_axis_off()
    axis.set_aspect("equal")

    plt.tight_layout()
    plt.show()
    return (road_classes,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Statistical Analysis
    ### Examine Population vs Nr. of charging stations
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    für jede Gemeinde:
       Zähle Ladestationen innerhalb Gemeinde
       neue Column für Anzahl/ pro gemeinde -->
       Plot Anzahl / pro Gemeinde zu EW
    """)
    return


@app.function
def count_charging_stations_for_municipality(name, municipalities_gdf, charging_stations_gdf):
    # Filter the municipality by name
    municipality = municipalities_gdf[municipalities_gdf['name'] == name]

    if municipality.empty:
        print(f"Municipality '{name}' not found.")
        return 0

    # Get the geometry of the municipality
    municipality_geometry = municipality.iloc[0].geometry

    # Count charging stations within the municipality geometry
    count = charging_stations_gdf[charging_stations_gdf.geometry.within(municipality_geometry)].shape[0]

    return count


@app.cell
def _(charging_stations, cities_utm, municipalities):
    cities_utm["charging_station_count"] = cities_utm["name"].apply(
        lambda name: count_charging_stations_for_municipality(name, municipalities, charging_stations)
    )
    return


@app.cell
def _(cities_utm, pd):
    cities_utm["population"] = (
        cities_utm["population"]
        .str.replace(" ", "", regex=False)
        .pipe(pd.to_numeric, errors="coerce")
        .fillna(0)
        .astype(int)
    )
    return


@app.cell
def _(cities_utm):
    cities_utm
    return


@app.cell
def _(cities_utm, plt):
    cities_filtered = cities_utm[cities_utm["name"] != "Graz"]

    _fig, _ax = plt.subplots(figsize=(12, 8))
    _ax.scatter(
        cities_filtered["population"],
        cities_filtered["charging_station_count"],
        alpha=0.7,
        edgecolors="black"
    )

    top10 = cities_filtered.nlargest(10, "charging_station_count")

    # Add labels for the 10 municipalities with the most charging stations
    for _, row in top10.iterrows():
        _ax.annotate(
            row["name"],
            (row["population"], row["charging_station_count"]),
            fontsize=9,
            fontweight="bold",
            xytext=(5, 5),
            textcoords="offset points"
        )

    _ax.set_xlim(0, cities_filtered["population"].max() * 1.1)
    _ax.set_ylim(0, cities_filtered["charging_station_count"].max() * 1.1)
    _ax.set_xlabel("Population (inhabitants)")
    _ax.set_ylabel("Number of charging stations")
    _ax.set_title("Population vs. Charging Stations by Municipality in Styria [Graz excluded]")

    _ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.show()
    return


@app.cell
def _(charging_stations_utm):
    charging_stations_utm
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Comparison of different charger types
    """)
    return


@app.cell
def _(charging_stations_utm):
    slow = charging_stations_utm[charging_stations_utm["Capacity kWh"] <11]
    normal = charging_stations_utm[
        (charging_stations_utm["Capacity kWh"] >= 11) &
        (charging_stations_utm["Capacity kWh"] < 22)
    ]
    fast = charging_stations_utm[
        (charging_stations_utm["Capacity kWh"] >= 22) &
        (charging_stations_utm["Capacity kWh"] < 50)
    ]
    ultra_fast = charging_stations_utm[
        (charging_stations_utm["Capacity kWh"] >= 50) &
        (charging_stations_utm["Capacity kWh"] < 150)
    ]
    HPC = charging_stations_utm[charging_stations_utm["Capacity kWh"] >= 150]
    return fast, normal, slow, ultra_fast


@app.cell
def _(fast, normal, plt, slow, ultra_fast):
    categories = ["Slow", "Medium", "Fast", "Ultra-fast"]
    counts = [
        len(slow),
        len(normal),
        len(fast),
        len(ultra_fast)
    ]

    plt.figure(figsize=(10, 6))

    plt.bar(categories, counts, edgecolor="black")

    plt.xlabel("Power category")
    plt.ylabel("Number of charging stations")
    plt.title("Distribution of Charging Stations by Charging Speed")

    for i, count in enumerate(counts):
        plt.text(i, count, str(count), ha="center", va="bottom")

    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Spatial Analysis
    ### Median Distance from road category to charger
    """)
    return


@app.cell
def _(charging_stations_utm, pd, road_classes, streets_utm):
    distances = pd.DataFrame(index=charging_stations_utm.index)

    for road_type, classes in road_classes.items():

        selected_roads = streets_utm[
            streets_utm["fclass"].isin(classes)
        ]

        roads_union = selected_roads.geometry.union_all()

        distances[road_type] = (
            charging_stations_utm.geometry.distance(roads_union) / 1000
        )

    distances.head()
    return (distances,)


@app.cell
def _(Line2D, distances, plt, sns):
    _fig, _ax = plt.subplots(figsize=(12, 7))

    sns.boxplot(
        data=distances,
        palette=["skyblue", "lightgreen", "orange"],
        showfliers=True,
        ax=_ax
    )

    _ax.set_title(
        "Distance Between Charging Infrastructure and Road Categories"
    )

    _ax.set_xlabel("Type of Road")
    _ax.set_ylabel("Distance (km)")

    _ax.grid(axis="y", alpha=0.3)

    medians = distances.median()

    legend_elements = [
        Line2D(
            [0], [0],
            color="none",
            label=f"{name} median: {value:.2f} km"
        )
        for name, value in medians.items()
    ]

    _ax.legend(
        handles=legend_elements,
        title="Median Distances",
        loc="upper right"
    )
    plt.tight_layout()
    plt.show()

    print("Median distances to road categories (km):")
    print(distances.median())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Charging Infrastructure Proximity to Highways
    """)
    return


@app.cell
def _(charging_stations_utm, np, streets_utm):
    # Select highways
    highways = streets_utm[
        streets_utm["fclass"].isin(["motorway", "motorway_link"])
    ]

    # Combine highway geometries
    highways_union = highways.geometry.union_all()

    # Calculate distance from every charging station to nearest highway
    highway_distances = (
        charging_stations_utm.geometry.distance(highways_union) / 1000
    )

    print(highway_distances.describe())

    # Sort distances
    sorted_distances = np.sort(highway_distances.dropna())

    # Calculate cumulative percentage
    cumulative_percentage = (
        np.arange(1, len(sorted_distances) + 1)
        / len(sorted_distances) * 100
    )
    return cumulative_percentage, sorted_distances


@app.cell
def _(cumulative_percentage, np, plt, sorted_distances):
    _fig, _ax = plt.subplots(figsize=(12, 7))

    _ax.plot(
        sorted_distances,
        cumulative_percentage,
        marker="o",
        markersize=2.5,
        linewidth=1.5,
        color="tab:blue"
    )

    _ax.set_title("Charging Infrastructure Proximity to Highways")
    _ax.set_xlabel("Distance to Highway (Kilometers)")
    _ax.set_ylabel("Stations Within Radius (%)")

    _ax.set_xlim(0, (sorted_distances.max()))
    _ax.set_ylim(0, 95)

    _ax.set_xticks(np.arange(0, 65, 5))
    _ax.set_yticks(np.arange(0, 101, 20))

    _ax.grid(True, linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.show()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Spatial Distribution of chargin stations in remark to a hexagon Grid (1 Cell = 5,16 sqrkm)
    Claude helped creating this
    """)
    return


@app.cell
def _(
    CRS,
    Polygon,
    boundary_utm,
    charging_stations_utm,
    gpd,
    h3,
    plt,
    streets_utm,
):
    # Convert Styria boundary to WGS84
    boundary_wgs84 = boundary_utm.to_crs("EPSG:4326")

    # Get boundary geometry
    styria_polygon = boundary_wgs84.geometry.union_all()

    # Convert polygon to GeoJSON format
    styria_geojson = styria_polygon.__geo_interface__

    # Generate H3 cells
    resolution = 7

    hex_ids = h3.geo_to_cells(
        styria_geojson,
        resolution
    )

    print(f"Number of H3 hexagons: {len(hex_ids)}")

    # Create H3 hexagon polygons
    hex_grid = gpd.GeoDataFrame(
        {"hex_id": list(hex_ids)},
        geometry=[
            Polygon(
                [(lng, lat) for lat, lng in h3.cell_to_boundary(hex_id)]
            )
            for hex_id in hex_ids
        ],
        crs="EPSG:4326"
    )

    # Project hexagons to UTM
    hex_grid = hex_grid.to_crs(CRS)

    # Calculate hexagon areas in km²
    hex_grid["area_km2"] = hex_grid.geometry.area / 1_000_000


    # ---------------------------------
    # Assign charging stations to H3 cells
    # ---------------------------------

    charging_wgs84 = charging_stations_utm.to_crs("EPSG:4326")

    charging_wgs84["hex_id"] = charging_wgs84.geometry.apply(
        lambda point: h3.latlng_to_cell(
            point.y,
            point.x,
            resolution
        )
    )

    # Count charging stations per H3 cell
    station_counts = (
        charging_wgs84
        .groupby("hex_id")
        .size()
        .reset_index(name="charging_station_count")
    )

    # Join counts to the H3 grid
    hex_grid_analysis = hex_grid.merge(
        station_counts,
        on="hex_id",
        how="left"
    )

    # Fill cells without charging stations
    hex_grid_analysis["charging_station_count"] = (
        hex_grid_analysis["charging_station_count"]
        .fillna(0)
        .astype(int)
    )

    # Calculate station density
    hex_grid_analysis["stations_per_km2"] = (
        hex_grid_analysis["charging_station_count"]
        / hex_grid_analysis["area_km2"]
    )


    # ---------------------------------
    # Visualisation: Four maps
    # ---------------------------------

    _fig, _axes = plt.subplots(2, 2, figsize=(18, 16))

    # Plot 1: H3 grid outline
    # Plot boundary
    boundary_utm.plot(
        ax=_axes[0, 0],
        facecolor="none",
        edgecolor="black",
        zorder=1
    )

    # Define road classes
    _road_classes = {
        "Highways": ["motorway", "motorway_link"],
        "Trunks": ["trunk", "trunk_link"],
        "Primary roads": ["primary", "primary_link"],
        "Secondary roads": ["secondary", "secondary_link"]
    }

    # Define colours and line widths
    _road_styles = {
        "Highways": {"color": "red", "linewidth": 2},
        "Trunks": {"color": "orange", "linewidth": 1.5},
        "Primary roads": {"color": "gold", "linewidth": 1},
        "Secondary roads": {"color": "grey", "linewidth": 0.5}
    }

    for _road, _types in _road_classes.items():
        streets_utm[streets_utm["fclass"].isin(_types)].plot(
            ax=_axes[0, 0],
            label=_road,
            zorder=3,
            alpha=0.7,
            **_road_styles[_road]
        )

    _axes[0, 0].set_title("Road Network")
    _axes[0, 0].set_axis_off()


    # ---------------------------------
    # Plot 2: Charging station count
    # ---------------------------------

    hex_grid_analysis.plot(
        column="charging_station_count",
        ax=_axes[1, 1],
        cmap="YlOrRd",
        legend=True,
        linewidth=0.2,
        edgecolor="grey"
    )

    boundary_utm.boundary.plot(
        ax=_axes[1, 1],
        color="black",
        linewidth=1
    )

    _axes[1, 1].set_title("Charging Station Count")
    _axes[1, 1].set_axis_off()



    # ---------------------------------
    # Plot 3: Charging station density
    # ---------------------------------

    hex_grid_analysis.plot(
        column="stations_per_km2",
        ax=_axes[1, 0],
        cmap="plasma",
        legend=True,
        linewidth=0.2,
        edgecolor="grey"
    )

    boundary_utm.boundary.plot(
        ax=_axes[1, 0],
        color="black",
        linewidth=1
    )

    _axes[1, 0].set_title("Charging Station Density (per km²)")
    _axes[1, 0].set_axis_off()


    # ---------------------------------
    # Plot 4: H3 grid and Styria boundary only
    # ---------------------------------

    hex_grid.plot(
        ax=_axes[0, 1],
        facecolor="none",
        edgecolor="grey",
        linewidth=0.4,
        zorder=2
    )

    boundary_utm.boundary.plot(
        ax=_axes[0, 1],
        color="black",
        linewidth=1.5,
        zorder=3
    )

    _axes[0, 1].set_title("H3 Hexagonal Grid (Resolution 7)")
    _axes[0, 1].set_axis_off()


    # ---------------------------------
    # Overall figure formatting
    # ---------------------------------

    _fig.suptitle(
        "Spatial Distribution of EV Charging Infrastructure in Styria\n"
        "1 Hexagon ≈ 5.16 km²",
        fontsize=16
    )

    _fig.tight_layout(rect=[0, 0, 1, 0.94])

    _fig
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### TO DO
    - Implement Scoring System from scoring system
    - better documentation
    - map creation
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
 
    """)
    return


@app.cell
def _():
    def _(mo):
        mo.md(r"""
        # Scoring System
        Each charging station receives a score made of two parts (Silvestri & Longo, 2026):

        1. **Road score** – based on the road category (multiplier) and the distance to the nearest road of that category
        2. **POI score** – based on the rank *k* of the station among the nearest stations of a POI and the distance to this POI

        The score is a *comparative heuristic*, not an absolute measure of adequacy.
        """)
        return

    return


@app.cell
def _():
    def _():
        # ---------------- Parameters (all taken from the paper, Table 2 + Algorithm 1) ----------------
        BASE_POINTS = 10  # "initial standard score of 10 points"

        # Multiplier per road category (tier 1: d < 1.75 km)
        ROAD_MULTIPLIERS = {
            "Highways": 2.0,
            "Trunks": 1.0,
            "Primary roads": 0.5,
            "Secondary roads": 0.25,
        }
        ROAD_TIER1_KM = 1.75   # full multiplier
        ROAD_TIER2_KM = 5.0    # half multiplier between 1.75 and 5 km

        # POI: points for the k-th closest charging station (10 / 3.33 / 2)
        K_POINTS = {1: 10.0, 3: 10 / 3, 5: 2.0}
        POI_TIER1_KM = 0.5     # full points
        POI_TIER2_KM = 1.0     # half points between 0.5 and 1 km
        return (
            BASE_POINTS,
            K_POINTS,
            POI_TIER1_KM,
            POI_TIER2_KM,
            ROAD_MULTIPLIERS,
            ROAD_TIER1_KM,
            ROAD_TIER2_KM,
        )

    return


@app.cell
def _():
    def _(
        BASE_POINTS,
        ROAD_MULTIPLIERS,
        ROAD_TIER1_KM,
        ROAD_TIER2_KM,
        distances,
        np,
        pd,
    ):
        # ---------------- 1) Road score ----------------
        # `distances` (km) already holds, for every station, the distance to the
        # nearest road of each category (columns = keys of ROAD_MULTIPLIERS).
        def compute_road_score(dist_km: pd.DataFrame) -> pd.DataFrame:
            out = pd.DataFrame(index=dist_km.index)
            for road, mult in ROAD_MULTIPLIERS.items():
                d = dist_km[road]
                out[f"score_{road}"] = np.select(
                    [d < ROAD_TIER1_KM, d < ROAD_TIER2_KM],
                    [BASE_POINTS * mult, BASE_POINTS * mult * 0.5],
                    default=0.0,
                )
            out["road_score"] = out.sum(axis=1)
            return out

        road_scores = compute_road_score(distances)
        road_scores.describe()
        return (road_scores,)

    return


@app.cell
def _():
    def _(
        K_POINTS,
        POI_TIER1_KM,
        POI_TIER2_KM,
        charging_stations_utm,
        np,
        pd,
        pois_centroids,
    ):
        from scipy.spatial import cKDTree

        # ---------------- 2) POI score ----------------
        # For every POI: find its 5 nearest charging stations. The station on rank 1
        # gets 10 pts, ranks 2-3 get 3.33 pts, ranks 4-5 get 2 pts. Points are full
        # if distance < 0.5 km, halved between 0.5 and 1 km, otherwise 0.
        # Points are accumulated on the charging station (a station can serve
        # several POIs).
        def points_for_rank(rank: int) -> float:
            if rank == 1:
                return K_POINTS[1]
            if rank <= 3:
                return K_POINTS[3]
            return K_POINTS[5]

        def compute_poi_score(stations, pois, k_max=5):
            st_xy = np.column_stack([stations.geometry.x, stations.geometry.y])
            poi_xy = np.column_stack([pois.geometry.x, pois.geometry.y])

            tree = cKDTree(st_xy)
            dist_m, idx = tree.query(poi_xy, k=min(k_max, len(stations)))

            poi_score = np.zeros(len(stations))
            poi_hits = np.zeros(len(stations), dtype=int)  # nr. of POIs contributing

            for p in range(len(pois)):
                for r in range(idx.shape[1]):
                    d_km = dist_m[p, r] / 1000
                    if d_km < POI_TIER1_KM:
                        factor = 1.0
                    elif d_km < POI_TIER2_KM:
                        factor = 0.5
                    else:
                        continue  # farther ranks are even farther away
                    poi_score[idx[p, r]] += points_for_rank(r + 1) * factor
                    poi_hits[idx[p, r]] += 1

            return pd.DataFrame(
                {"poi_score": poi_score, "poi_hits": poi_hits}, index=stations.index
            )

        poi_scores = compute_poi_score(charging_stations_utm, pois_centroids)
        poi_scores.describe()
        return (poi_scores,)

    return


@app.cell
def _():
    def _(charging_stations_utm, poi_scores, road_scores):
        # ---------------- 3) Total score per station ----------------
        scored_stations = charging_stations_utm.join(road_scores).join(poi_scores)
        scored_stations["total_score"] = (
            scored_stations["road_score"] + scored_stations["poi_score"]
        )
        print(scored_stations[["road_score", "poi_score", "total_score"]].describe())
        return (scored_stations,)

    return


@app.cell
def _():
    def _(np, pd, plt, scored_stations):
        # ---------------- Fig. 9 equivalent: station count by score bin ----------------
        _bins = [0, 5, 10, 15, 20, np.inf]
        _labels = ["0-5", "5-10", "10-15", "15-20", "20+"]
        _binned = pd.cut(
            scored_stations["total_score"], bins=_bins, labels=_labels, right=False
        )
        _counts = _binned.value_counts().reindex(_labels)

        _fig, _ax = plt.subplots(figsize=(10, 6))
        _ax.bar(_labels, _counts.values, edgecolor="black")
        for _i, _c in enumerate(_counts.values):
            _ax.text(_i, _c, str(_c), ha="center", va="bottom")
        _ax.set_xlabel("Score range")
        _ax.set_ylabel("Number of charging stations")
        _ax.set_title("Distribution of Charging Station Scores")
        _ax.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        plt.show()
        return

    return


@app.cell
def _():
    def _(h3, hex_grid_analysis, pd, scored_stations):
        # ---------------- 4) Aggregate scores per hexagon ----------------
        H3_RES = 7  # must match the resolution used for hex_grid_analysis

        _wgs = scored_stations.to_crs("EPSG:4326")
        _wgs["hex_id"] = [h3.latlng_to_cell(p.y, p.x, H3_RES) for p in _wgs.geometry]

        hex_scores = (
            _wgs.groupby("hex_id")
            .agg(
                mean_score=("total_score", "mean"),
                sum_score=("total_score", "sum"),
                n_stations=("total_score", "size"),
            )
            .reset_index()
        )

        hex_scored = hex_grid_analysis.merge(hex_scores, on="hex_id", how="left")
        hex_scored[["mean_score", "sum_score", "n_stations"]] = hex_scored[
            ["mean_score", "sum_score", "n_stations"]
        ].fillna(0)
        hex_scored["station_density"] = hex_scored["n_stations"] / hex_scored["area_km2"]
        hex_scored[["mean_score", "sum_score", "n_stations", "station_density"]].describe()
        return (hex_scored,)

    return


@app.cell
def _():
    def _(hex_scored, np, pd):
        # ---------------- 5) Underserved zones ----------------
        # Paper: compare "scoring peers" (cells with similar score) and flag those
        # in the first quartile of the station-count distribution, i.e. cells that
        # are, ceteris paribus, served by fewer stations.
        # Cells WITHOUT any station are kept separate (score undefined, but they
        # are the most obvious gaps) - they would otherwise dominate the quartile.
        _bins = [0, 5, 10, 15, 20, np.inf]
        _labels = ["0-5", "5-10", "10-15", "15-20", "20+"]

        hex_scored["score_bin"] = pd.cut(
            hex_scored["mean_score"], bins=_bins, labels=_labels, right=False
        )

        _has_station = hex_scored["n_stations"] > 0
        _q1 = (
            hex_scored[_has_station]
            .groupby("score_bin", observed=True)["n_stations"]
            .transform(lambda s: s.quantile(0.25))
        )

        hex_scored["underserved"] = False
        hex_scored.loc[_has_station, "underserved"] = (
            hex_scored.loc[_has_station, "n_stations"] <= _q1
        )
        hex_scored["empty"] = ~_has_station

        print(f"Hexagons total:                  {len(hex_scored)}")
        print(f"Hexagons without any station:    {hex_scored['empty'].sum()}")
        print(f"Underserved (Q1 within peers):   {hex_scored['underserved'].sum()}")
        return

    return


@app.cell
def _():
    def _(boundary_utm, hex_scored, plt):
        # ---------------- 6) Maps (Fig. 10 equivalent) ----------------
        _fig, _axes = plt.subplots(1, 2, figsize=(20, 9))

        # (a) mean score per hexagon
        hex_scored.plot(
            column="mean_score", ax=_axes[0], cmap="YlOrRd", legend=True,
            legend_kwds={"label": "Mean score", "shrink": 0.6},
            linewidth=0.1, edgecolor="grey",
        )
        boundary_utm.boundary.plot(ax=_axes[0], color="black", linewidth=1)
        _axes[0].set_title("(a) Mean charging infrastructure score per hexagon")
        _axes[0].set_axis_off()

        # (b) underserved zones
        hex_scored.plot(ax=_axes[1], facecolor="whitesmoke", edgecolor="lightgrey", linewidth=0.2)
        hex_scored[hex_scored["empty"]].plot(ax=_axes[1], color="lightcoral", label="No station")
        hex_scored[hex_scored["underserved"]].plot(ax=_axes[1], color="royalblue", label="Underserved (Q1 of count)")
        boundary_utm.boundary.plot(ax=_axes[1], color="black", linewidth=1)
        _axes[1].legend(loc="upper right")
        _axes[1].set_title("(b) Underserved zones")
        _axes[1].set_axis_off()

        _fig.suptitle("Charging Infrastructure Scoring – Styria", fontsize=16)
        plt.tight_layout()
        _fig
        return

    return


@app.cell
def _(mo):
    # Each block between the ===== lines is ONE marimo cell. Paste only the code, nothing else.
    # Needs no changes to your existing cells.

    # ===================== CELL 1 =====================
    mo.md(r"""
    ## Scoring System
    Implemented after Silvestri & Longo (2026). Every charging station gets

    1. a **road score**: 10 points x multiplier (highway 2, trunk 1, primary 0.5, secondary 0.25)
       if the nearest road of that class is closer than 1.75 km, half of it between 1.75 and 5 km
    2. a **POI score**: for each POI the closest station gets 10 points, stations on rank 2-3 get 3.33
       and on rank 4-5 get 2 points. Full points below 0.5 km, half between 0.5 and 1 km

    The scores are aggregated per H3 hexagon; hexagons in the lowest quartile of station count
    among cells with a similar mean score are marked as underserved.
    The score is a comparative heuristic, not an absolute measure of adequacy.
    """)
    return


@app.cell
def _(
    CRS,
    Polygon,
    boundary_utm,
    charging_stations_utm,
    distances,
    gpd,
    h3,
    np,
    pd,
    plt,
    pois_centroids,
    sns,
):
    from scipy.spatial import cKDTree as _KDTree
    from matplotlib.patches import Patch as _Patch

    # ---------------------------------
    # Scoring parameters (paper, Table 2 + Algorithm 1)
    # ---------------------------------

    _base_points = 10
    _road_multipliers = {
        "Highways": 2.0,
        "Trunks": 1.0,
        "Primary roads": 0.5,
        "Secondary roads": 0.25
    }
    _road_tier1_km = 1.75
    _road_tier2_km = 5.0

    _k_points = {1: 10.0, 3: 10 / 3, 5: 2.0}
    _poi_tier1_km = 0.5
    _poi_tier2_km = 1.0


    # ---------------------------------
    # 1) Road score (uses the distances calculated before, in km)
    # ---------------------------------

    _road_score = pd.DataFrame(index=distances.index)

    for _road, _mult in _road_multipliers.items():
        _dist = distances[_road]
        _road_score[_road] = np.select(
            [_dist < _road_tier1_km, _dist < _road_tier2_km],
            [_base_points * _mult, _base_points * _mult * 0.5],
            default=0.0
        )


    # ---------------------------------
    # 2) POI score (5 nearest stations per POI)
    # ---------------------------------

    _station_xy = np.column_stack([
        charging_stations_utm.geometry.x,
        charging_stations_utm.geometry.y
    ])
    _poi_xy = np.column_stack([
        pois_centroids.geometry.x,
        pois_centroids.geometry.y
    ])

    _dist_m, _idx = _KDTree(_station_xy).query(_poi_xy, k=5)

    _poi_score = np.zeros(len(charging_stations_utm))

    for _p in range(len(_poi_xy)):
        for _rank in range(5):
            _d_km = _dist_m[_p, _rank] / 1000

            if _d_km < _poi_tier1_km:
                _factor = 1.0
            elif _d_km < _poi_tier2_km:
                _factor = 0.5
            else:
                continue

            if _rank == 0:
                _pts = _k_points[1]
            elif _rank <= 2:
                _pts = _k_points[3]
            else:
                _pts = _k_points[5]

            _poi_score[_idx[_p, _rank]] += _pts * _factor


    # ---------------------------------
    # 3) Total score per station
    # ---------------------------------

    scored_stations = charging_stations_utm.copy()
    scored_stations["road_score"] = _road_score.sum(axis=1)
    scored_stations["poi_score"] = _poi_score
    scored_stations["total_score"] = (
        scored_stations["road_score"] + scored_stations["poi_score"]
    )

    print(scored_stations[["road_score", "poi_score", "total_score"]].describe())


    # ---------------------------------
    # 4) H3 grid (same as before) and aggregation of the scores
    # ---------------------------------

    _resolution = 7

    _styria_geojson = (
        boundary_utm.to_crs("EPSG:4326").geometry.union_all().__geo_interface__
    )
    _hex_ids = h3.geo_to_cells(_styria_geojson, _resolution)

    _hex_grid = gpd.GeoDataFrame(
        {"hex_id": list(_hex_ids)},
        geometry=[
            Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(_hex_id)])
            for _hex_id in _hex_ids
        ],
        crs="EPSG:4326"
    ).to_crs(CRS)

    _hex_grid["area_km2"] = _hex_grid.geometry.area / 1_000_000

    _scored_wgs84 = scored_stations.to_crs("EPSG:4326")
    _scored_wgs84["hex_id"] = _scored_wgs84.geometry.apply(
        lambda point: h3.latlng_to_cell(point.y, point.x, _resolution)
    )

    _hex_scores = (
        _scored_wgs84
        .groupby("hex_id")
        .agg(
            mean_score=("total_score", "mean"),
            n_stations=("total_score", "size")
        )
        .reset_index()
    )

    hex_analysis = _hex_grid.merge(_hex_scores, on="hex_id", how="left")
    hex_analysis["mean_score"] = hex_analysis["mean_score"].fillna(0)
    hex_analysis["n_stations"] = hex_analysis["n_stations"].fillna(0).astype(int)


    # ---------------------------------
    # 5) Underserved zones
    # ---------------------------------

    _score_labels = ["0-5", "5-10", "10-15", "15-20", "20+"]

    hex_analysis["score_bin"] = pd.cut(
        hex_analysis["mean_score"],
        bins=[0, 5, 10, 15, 20, np.inf],
        labels=_score_labels,
        right=False
    )

    _has_station = hex_analysis["n_stations"] > 0

    _q1 = (
        hex_analysis[_has_station]
        .groupby("score_bin", observed=True)["n_stations"]
        .transform(lambda x: x.quantile(0.25))
    )

    hex_analysis["underserved"] = False
    hex_analysis.loc[_has_station, "underserved"] = (
        hex_analysis.loc[_has_station, "n_stations"] <= _q1
    )
    hex_analysis["empty"] = ~_has_station

    print(f"Hexagons: {len(hex_analysis)}")
    print(f"Hexagons without charging station: {hex_analysis['empty'].sum()}")
    print(f"Underserved hexagons: {hex_analysis['underserved'].sum()}")


    # ---------------------------------
    # Visualisation: Four plots
    # ---------------------------------

    _fig, _axes = plt.subplots(2, 2, figsize=(20, 18))

    # Plot 1: Distance POI -> 1 / 3 / 5 nearest stations (Fig. 8)
    _poi_dist = pd.DataFrame({
        "amenity": pois_centroids["amenity"].values,
        "1": _dist_m[:, 0] / 1000,
        "3": _dist_m[:, :3].mean(axis=1) / 1000,
        "5": _dist_m[:, :5].mean(axis=1) / 1000
    })

    sns.boxplot(
        data=_poi_dist.melt(id_vars="amenity", var_name="k", value_name="km"),
        x="amenity",
        y="km",
        hue="k",
        palette="GnBu",
        ax=_axes[0, 0]
    )
    _axes[0, 0].set_title("Distance from POIs to the 1, 3 and 5 nearest charging stations")
    _axes[0, 0].set_xlabel("Amenity")
    _axes[0, 0].set_ylabel("Distance (km)")
    _axes[0, 0].legend(title="Nearest stations")
    _axes[0, 0].grid(axis="y", alpha=0.3)


    # Plot 2: Station count per hexagon by mean score range (Fig. 9)
    sns.boxplot(
        data=hex_analysis[_has_station],
        x="score_bin",
        y="n_stations",
        order=_score_labels,
        color="tab:blue",
        ax=_axes[0, 1]
    )
    _axes[0, 1].set_title("Charging Stations per Hexagon by Mean Score Range")
    _axes[0, 1].set_xlabel("Mean score range")
    _axes[0, 1].set_ylabel("Number of charging stations")
    _axes[0, 1].grid(alpha=0.3)


    # Plot 3: Mean score per hexagon (Fig. 10a)
    hex_analysis.plot(
        column="mean_score",
        ax=_axes[1, 0],
        cmap="YlOrRd",
        legend=True,
        linewidth=0.2,
        edgecolor="grey"
    )

    boundary_utm.boundary.plot(
        ax=_axes[1, 0],
        color="black",
        linewidth=1
    )

    _axes[1, 0].set_title("Mean Charging Infrastructure Score per Hexagon")
    _axes[1, 0].set_axis_off()


    # Plot 4: Underserved zones (Fig. 10b)
    hex_analysis.plot(
        ax=_axes[1, 1],
        facecolor="whitesmoke",
        edgecolor="lightgrey",
        linewidth=0.2
    )

    hex_analysis[hex_analysis["empty"]].plot(
        ax=_axes[1, 1],
        color="lightcoral"
    )

    hex_analysis[hex_analysis["underserved"]].plot(
        ax=_axes[1, 1],
        color="royalblue"
    )

    boundary_utm.boundary.plot(
        ax=_axes[1, 1],
        color="black",
        linewidth=1
    )

    _axes[1, 1].legend(
        handles=[
            _Patch(color="royalblue", label="Underserved (lowest quartile of count)"),
            _Patch(color="lightcoral", label="No charging station")
        ],
        loc="upper right"
    )
    _axes[1, 1].set_title("Underserved Zones")
    _axes[1, 1].set_axis_off()


    # ---------------------------------
    # Overall figure formatting
    # ---------------------------------

    _fig.suptitle(
        "Scoring of EV Charging Infrastructure in Styria\n"
        "1 Hexagon ≈ 5.16 km²",
        fontsize=16
    )

    _fig.tight_layout(rect=[0, 0, 1, 0.94])

    _fig
    return


if __name__ == "__main__":
    app.run()
