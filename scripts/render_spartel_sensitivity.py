from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT
    / "sources"
    / "cache"
    / "open-data"
    / "emodnet_spartel_2024_mean_lat_35.70_36.10_lon_-6.30_-5.70.tif"
)
OUT_JSON = ROOT / "research" / "phase2" / "spartel-sensitivity.json"
OUT_PNG = ROOT / "plates" / "spartel-palaeotopography-sensitivity.png"

CENTER_LON = -5.966667
CENTER_LAT = 35.916667
RADIUS_KM = 5.0
CROP = (-6.04, 35.97, -5.90, 35.86)
THRESHOLDS = (-55, -60, -65, -70, -72, -75, -80, -90, -100, -120, -130)
SHOM_FOOTPRINT = (-6.0021, 35.8979, -5.9396, 35.9188)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_crop() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Read the public GeoTIFF through GDAL's XYZ stream.

    The workspace Python runtime has plotting support but no GDAL bindings.
    Streaming a small crop avoids adding a second raster stack and preserves
    GDAL's interpretation of axis order and GeoTIFF geotransform.
    """

    west, north, east, south = CROP
    command = [
        "gdal_translate",
        "-q",
        "-projwin",
        str(west),
        str(north),
        str(east),
        str(south),
        "-of",
        "XYZ",
        str(SOURCE),
        "/vsistdout/",
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    rows = np.loadtxt(result.stdout.splitlines())
    x_values = np.unique(rows[:, 0])
    y_values = np.unique(rows[:, 1])[::-1]
    z_values = rows[:, 2].reshape(len(y_values), len(x_values))
    return x_values, y_values, z_values


def radius_mask(x_grid: np.ndarray, y_grid: np.ndarray) -> np.ndarray:
    """
    Use a local equirectangular distance for the five-kilometre desk AOI.

    At this scale the approximation error is negligible relative to the
    roughly 115 m source cells and avoids suggesting survey-grade geodesy.
    """

    dx = (x_grid - CENTER_LON) * 111.320 * math.cos(math.radians(CENTER_LAT))
    dy = (y_grid - CENTER_LAT) * 110.574
    return np.hypot(dx, dy) <= RADIUS_KM


def largest_component_cells(mask: np.ndarray) -> int:
    """
    Return the largest eight-connected emergent patch.

    Diagonal connectivity is intentionally permissive for a coarse screening
    grid. The result is a sensitivity descriptor, not a coastline model.
    """

    visited = np.zeros(mask.shape, dtype=bool)
    largest = 0
    height, width = mask.shape
    for row in range(height):
        for col in range(width):
            if not mask[row, col] or visited[row, col]:
                continue
            stack = [(row, col)]
            visited[row, col] = True
            count = 0
            while stack:
                current_row, current_col = stack.pop()
                count += 1
                for row_offset in (-1, 0, 1):
                    for col_offset in (-1, 0, 1):
                        if row_offset == 0 and col_offset == 0:
                            continue
                        next_row = current_row + row_offset
                        next_col = current_col + col_offset
                        if (
                            0 <= next_row < height
                            and 0 <= next_col < width
                            and mask[next_row, next_col]
                            and not visited[next_row, next_col]
                        ):
                            visited[next_row, next_col] = True
                            stack.append((next_row, next_col))
            largest = max(largest, count)
    return largest


def build_results(
    x_values: np.ndarray,
    y_values: np.ndarray,
    z_values: np.ndarray,
) -> tuple[dict, np.ndarray]:
    """
    Quantify cells above candidate palaeo-sea levels inside the public AOI.

    Elevation is treated as modern LAT depth. No GIA, tectonic correction,
    sediment restoration, or vertical-datum conversion is silently applied.
    """

    x_grid, y_grid = np.meshgrid(x_values, y_values)
    mask = radius_mask(x_grid, y_grid)
    lon_step = float(np.median(np.diff(x_values)))
    lat_step = abs(float(np.median(np.diff(y_values))))
    cell_area_km2 = (
        lon_step
        * 111.320
        * math.cos(math.radians(CENTER_LAT))
        * lat_step
        * 110.574
    )

    valid_depths = z_values[mask]
    shallow_index = int(np.argmax(valid_depths))
    masked_positions = np.argwhere(mask)
    shallow_row, shallow_col = masked_positions[shallow_index]

    threshold_rows = []
    for threshold in THRESHOLDS:
        emergent = mask & (z_values >= threshold)
        count = int(emergent.sum())
        largest = largest_component_cells(emergent)
        threshold_rows.append(
            {
                "relative_sea_level_m": threshold,
                "emergent_cell_count": count,
                "emergent_area_km2": round(count * cell_area_km2, 4),
                "largest_component_area_km2": round(
                    largest * cell_area_km2, 4
                ),
            }
        )

    payload = {
        "title": "Spartel public-DTM palaeotopography sensitivity",
        "generated": "2026-07-24",
        "source": {
            "dataset": "EMODnet Digital Bathymetry DTM 2024 mean depth",
            "doi": "10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1",
            "vertical_reference": "Lowest Astronomical Tide",
            "nominal_resolution": "1/16 arc-minute, about 115 m",
            "sha256": sha256(SOURCE),
            "prevailing_source_at_public_center": "IEO composite DTM 291711",
        },
        "aoi": {
            "center": [CENTER_LON, CENTER_LAT],
            "radius_km": RADIUS_KM,
            "role": "public desk-study falsification AOI, not a site boundary",
        },
        "grid": {
            "cell_area_km2_at_center": round(cell_area_km2, 6),
            "crop_wgs84": list(CROP),
            "shallowest_cell_in_aoi": {
                "longitude": round(float(x_values[shallow_col]), 8),
                "latitude": round(float(y_values[shallow_row]), 8),
                "depth_m_lat": round(float(z_values[shallow_row, shallow_col]), 3),
            },
        },
        "thresholds": threshold_rows,
        "published_high_resolution_comparator": {
            "source": "Gutscher 2005, DOI 10.1130/G21597.1",
            "grid_spacing_m": 5,
            "reported_summit_depth_m": 52,
            "reported_eustatic_result_at_11_6_ka": (
                "under-500 m wave-swept islets / uninhabitable"
            ),
        },
        "interpretation": (
            "The open 2024 DTM yields no emergent cells at -55, -60, or -65 m "
            "inside the five-kilometre AOI. This does not supersede the published "
            "five-metre survey: the prevailing public source is a coarse composite "
            "with incomplete vertical-quality metadata. The disagreement is a "
            "data-recovery requirement, not a seabed-change signal."
        ),
    }
    return payload, mask


def render(
    x_values: np.ndarray,
    y_values: np.ndarray,
    z_values: np.ndarray,
    aoi_mask: np.ndarray,
    payload: dict,
) -> None:
    """
    Render the open-grid result and its resolution conflict in one plate.

    Empty -55/-60/-65 results are deliberate hard-negative evidence. The plate
    labels the published five-metre result separately to avoid merging two
    non-equivalent source products into a false reconstruction.
    """

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    x_grid, y_grid = np.meshgrid(x_values, y_values)
    sea_cmap = LinearSegmentedColormap.from_list(
        "spartel_sea",
        ["#091e3a", "#164b73", "#2f7f99", "#79b7b2", "#d4e7c5"],
    )
    fig = plt.figure(figsize=(15, 9))
    fig.patch.set_facecolor("#f7f4eb")
    grid = fig.add_gridspec(2, 3, height_ratios=(1.05, 1))
    ax_depth = fig.add_subplot(grid[:, 0:2])
    ax_curve = fig.add_subplot(grid[0, 2])
    ax_note = fig.add_subplot(grid[1, 2])

    levels = np.linspace(-350, -50, 25)
    filled = ax_depth.contourf(
        x_grid,
        y_grid,
        z_values,
        levels=levels,
        cmap=sea_cmap,
        extend="both",
    )
    contour_levels = [-130, -100, -90, -80, -72, -65, -60, -55]
    contours = ax_depth.contour(
        x_grid,
        y_grid,
        z_values,
        levels=contour_levels,
        colors="#f7f3e8",
        linewidths=0.9,
        alpha=0.85,
    )
    ax_depth.clabel(contours, fmt="%d m", fontsize=7)
    ax_depth.contour(
        x_grid,
        y_grid,
        aoi_mask.astype(float),
        levels=[0.5],
        colors="#f4c95d",
        linewidths=2.4,
    )
    ax_depth.plot(
        CENTER_LON,
        CENTER_LAT,
        marker="+",
        markersize=13,
        markeredgewidth=2,
        color="#f4c95d",
        label="public named-feature point",
    )

    shom_west, shom_south, shom_east, shom_north = SHOM_FOOTPRINT
    ax_depth.add_patch(
        Rectangle(
            (shom_west, shom_south),
            shom_east - shom_west,
            shom_north - shom_south,
            fill=False,
            edgecolor="#ef8354",
            linewidth=2,
            linestyle="--",
            label="2008 SHOM historical source footprint",
        )
    )
    shallow = payload["grid"]["shallowest_cell_in_aoi"]
    ax_depth.scatter(
        shallow["longitude"],
        shallow["latitude"],
        s=55,
        color="#ffffff",
        edgecolor="#101820",
        linewidth=1.2,
        zorder=8,
        label=f"open-grid shallowest cell: {shallow['depth_m_lat']:.1f} m",
    )
    ax_depth.set_title(
        "A · Public 2024 mean-depth grid",
        loc="left",
        fontsize=12,
        weight="bold",
        pad=25,
    )
    ax_depth.text(
        0,
        1.007,
        "Modern LAT depths · 1/16 arc-minute cells · yellow = 5 km desk AOI",
        transform=ax_depth.transAxes,
        fontsize=8,
        color="#4e5b61",
        va="bottom",
    )
    ax_depth.set_xlabel("Longitude (WGS84)")
    ax_depth.set_ylabel("Latitude (WGS84)")
    ax_depth.set_aspect(
        1 / math.cos(math.radians(CENTER_LAT)),
        adjustable="box",
    )
    ax_depth.grid(color="#ffffff", linewidth=0.45, alpha=0.35)
    ax_depth.legend(loc="lower left", fontsize=8, framealpha=0.92)
    colorbar = fig.colorbar(filled, ax=ax_depth, shrink=0.78, pad=0.02)
    colorbar.set_label("Mean depth relative to LAT (m)")

    threshold_rows = payload["thresholds"]
    threshold_values = [row["relative_sea_level_m"] for row in threshold_rows]
    areas = [row["emergent_area_km2"] for row in threshold_rows]
    ax_curve.plot(
        threshold_values,
        areas,
        color="#1f5f6b",
        marker="o",
        linewidth=2.4,
    )
    ax_curve.axvspan(-65, -55, color="#ef8354", alpha=0.18)
    ax_curve.axvline(-52, color="#8f2d56", linestyle="--", linewidth=1.5)
    ax_curve.text(
        -53,
        max(areas) * 0.55,
        "published 5 m-grid\nsummit ≈ −52 m",
        fontsize=7.5,
        color="#8f2d56",
        ha="right",
        va="center",
    )
    ax_curve.set_title(
        "B · Eustatic-only sensitivity",
        loc="left",
        fontsize=11,
        weight="bold",
        pad=10,
    )
    ax_curve.set_xlabel("Assumed relative sea level (m)")
    ax_curve.set_ylabel("Emergent cell area in AOI (km²)")
    ax_curve.grid(color="#ffffff", linewidth=0.7)
    ax_curve.set_facecolor("#ebe7dc")

    ax_note.axis("off")
    ax_note.set_facecolor("#f7f4eb")
    table = {row["relative_sea_level_m"]: row for row in threshold_rows}
    note = (
        "C · What the open grid says\n\n"
        f"−55 m: {table[-55]['emergent_area_km2']:.2f} km²\n"
        f"−60 m: {table[-60]['emergent_area_km2']:.2f} km²\n"
        f"−65 m: {table[-65]['emergent_area_km2']:.2f} km²\n"
        f"−80 m: {table[-80]['emergent_area_km2']:.2f} km²\n\n"
        "What the published 5 m grid says\n\n"
        "Summit ≈ 52 m depth; at 11.6 ka the\n"
        "eustatic model leaves under-500 m,\n"
        "wave-swept, uninhabitable islets.\n\n"
        "Interpretation\n\n"
        "The ≈20 m summit mismatch is a source/\n"
        "resolution and vertical-quality problem.\n"
        "It is not evidence of recent subsidence,\n"
        "a structure, or an archaeological site.\n"
        "Recover TV-GIB and SHOM raw soundings\n"
        "before refining the palaeocoast."
    )
    ax_note.text(
        0.02,
        0.98,
        note,
        ha="left",
        va="top",
        fontsize=8.15,
        linespacing=1.16,
        color="#182428",
    )

    fig.suptitle(
        "Spartel/Majuán palaeotopography sensitivity — a source-conflict plate",
        x=0.02,
        y=0.985,
        ha="left",
        fontsize=17,
        weight="bold",
    )
    fig.text(
        0.02,
        0.006,
        "Derived public-data plate · no archaeological inference · "
        "no GIA/tectonic correction · modern LAT vertical reference · "
        "EMODnet DTM 2024 DOI 10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1",
        fontsize=8,
        color="#4e5b61",
    )
    fig.subplots_adjust(
        left=0.055,
        right=0.98,
        top=0.90,
        bottom=0.075,
        wspace=0.40,
        hspace=0.32,
    )
    fig.savefig(OUT_PNG, dpi=240, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    x_values, y_values, z_values = load_crop()
    payload, aoi_mask = build_results(x_values, y_values, z_values)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    render(x_values, y_values, z_values, aoi_mask, payload)
    print(OUT_JSON)
    print(OUT_PNG)


if __name__ == "__main__":
    main()
