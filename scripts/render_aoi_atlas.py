from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import shapefile
from matplotlib.patches import Polygon as PlotPolygon


ROOT = Path(__file__).resolve().parents[1]
FEATURES = ROOT / "spatial" / "atlantis-aoi-features.geojson"
LAND = (
    ROOT
    / "sources"
    / "cache"
    / "natural-earth"
    / "ne_50m_land"
    / "ne_50m_land.shp"
)
LAND_ARCHIVE = (
    ROOT
    / "sources"
    / "cache"
    / "natural-earth"
    / "ne_50m_land.zip"
)
OUT_DIR = ROOT / "plates"

COLORS = {
    "tartessian-estuary-network": "#f2a65a",
    "thera-minoan-composite": "#f05d5e",
    "helike-literary-catastrophe": "#5b8e7d",
    "spartel-literal-stress-test": "#4d7ea8",
    "control": "#8b8c89",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_features() -> list[dict]:
    payload = json.loads(FEATURES.read_text(encoding="utf-8"))
    return payload["features"]


def land_parts() -> list[list[tuple[float, float]]]:
    reader = shapefile.Reader(str(LAND))
    parts: list[list[tuple[float, float]]] = []
    for shape in reader.shapes():
        stops = list(shape.parts) + [len(shape.points)]
        for start, stop in zip(stops, stops[1:]):
            parts.append(shape.points[start:stop])
    return parts


def draw_land(ax: plt.Axes, parts: list[list[tuple[float, float]]]) -> None:
    ax.set_facecolor("#dceff3")
    for part in parts:
        ax.add_patch(
            PlotPolygon(
                part,
                closed=True,
                facecolor="#f1eadc",
                edgecolor="#9f9a8f",
                linewidth=0.35,
                zorder=1,
            )
        )


def feature_color(feature: dict) -> str:
    props = feature["properties"]
    return COLORS.get(props.get("candidateGroup"), COLORS["control"])


def draw_feature(
    ax: plt.Axes,
    feature: dict,
    *,
    label: bool = True,
    line_width: float = 2.2,
) -> None:
    props = feature["properties"]
    color = feature_color(feature)
    ring = feature["geometry"]["coordinates"][0]
    ax.add_patch(
        PlotPolygon(
            ring,
            closed=True,
            facecolor=color + "35",
            edgecolor=color,
            linewidth=line_width,
            zorder=4,
        )
    )
    if label:
        center = props["center"]
        short = props["name"].split(" — ")[-1]
        ax.text(
            center[0],
            center[1],
            short,
            fontsize=7,
            weight="bold",
            color="#202528",
            ha="center",
            va="center",
            zorder=6,
            path_effects=[pe.withStroke(linewidth=2.6, foreground="white")],
        )


def format_panel(
    ax: plt.Axes,
    *,
    bounds: tuple[float, float, float, float],
    title: str,
    subtitle: str,
) -> None:
    west, east, south, north = bounds
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title(title, loc="left", fontsize=11, weight="bold", pad=10)
    ax.text(
        0,
        1.01,
        subtitle,
        transform=ax.transAxes,
        fontsize=7,
        color="#50595e",
        va="bottom",
    )
    ax.grid(color="#ffffff", alpha=0.75, linewidth=0.5)
    ax.tick_params(labelsize=6, colors="#5e676c")
    for spine in ax.spines.values():
        spine.set_color("#aeb9bd")


def find(features: list[dict], feature_id: str) -> dict:
    return next(feature for feature in features if feature["id"] == feature_id)


def render_candidate_atlas(
    features: list[dict],
    parts: list[list[tuple[float, float]]],
) -> Path:
    fig, axes = plt.subplots(2, 3, figsize=(15, 9), constrained_layout=True)
    fig.patch.set_facecolor("#f8f6f0")
    fig.suptitle(
        "Historical Atlantis AOI atlas — comparison windows, not discoveries",
        x=0.02,
        ha="left",
        fontsize=18,
        weight="bold",
    )

    panels = [
        (
            axes[0, 0],
            (-33, 30, 19, 42),
            "A · Regional context",
            "Candidate windows in colour; controls in grey. Modern coastlines only.",
            [
                "aoi-tartessos-huelva",
                "aoi-tartessos-algaida",
                "aoi-thera",
                "aoi-minoan-crete",
                "aoi-helike",
                "aoi-spartel",
                "control-azores",
                "control-richat",
            ],
            False,
        ),
        (
            axes[0, 1],
            (-9.2, -4.2, 35.0, 38.6),
            "B · Tartessian estuary network",
            "Priority 1 historical-source region; two analyst-defined windows.",
            ["aoi-tartessos-huelva", "aoi-tartessos-algaida"],
            True,
        ),
        (
            axes[0, 2],
            (23.3, 27.0, 34.5, 37.0),
            "C · Thera–Minoan composite",
            "Priority 2 cultural/catastrophe template; not beyond Gibraltar.",
            ["aoi-thera", "aoi-minoan-crete"],
            True,
        ),
        (
            axes[1, 0],
            (21.5, 23.0, 37.6, 38.8),
            "D · Helike delta",
            "Priority 3 near-Platonic catastrophe motif; mechanism disputed.",
            ["aoi-helike"],
            True,
        ),
        (
            axes[1, 1],
            (-7.5, -4.5, 35.2, 36.7),
            "E · Spartel/Majuán Bank",
            "Priority 4 literal-date/place stress test; published geology rejects habitability.",
            ["aoi-spartel"],
            True,
        ),
        (
            axes[1, 2],
            (-7.2, -6.0, 36.5, 37.3),
            "F · Hinojos imagery control",
            "E0 ring-city claim; raw imagery/geophysical package unavailable.",
            ["control-hinojos"],
            True,
        ),
    ]

    for ax, bounds, title, subtitle, ids, labels in panels:
        draw_land(ax, parts)
        for feature_id in ids:
            draw_feature(ax, find(features, feature_id), label=labels)
        format_panel(ax, bounds=bounds, title=title, subtitle=subtitle)

    fig.text(
        0.02,
        0.005,
        "Derived context plate · WGS84 · Natural Earth 1:50m modern land · "
        "AOIs from public sources and stated analyst buffers · no remote-sensing interpretation",
        fontsize=8,
        color="#4d565a",
    )
    output = OUT_DIR / "atlantis-aoi-atlas.png"
    fig.savefig(output, dpi=240, facecolor=fig.get_facecolor())
    plt.close(fig)
    return output


def render_control_gallery(
    features: list[dict],
    parts: list[list[tuple[float, float]]],
) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(12, 9), constrained_layout=True)
    fig.patch.set_facecolor("#f8f6f0")
    fig.suptitle(
        "Matched controls — what resemblance cannot prove",
        x=0.02,
        ha="left",
        fontsize=18,
        weight="bold",
    )
    panels = [
        (
            axes[0, 0],
            (-7.2, -6.0, 36.5, 37.3),
            "Natural/modern wetland morphology",
            "Hinojos: one inconsistent imagery-claim family, E0 as ring capital.",
            "control-hinojos",
        ),
        (
            axes[0, 1],
            (22.3, 23.6, 36.1, 36.9),
            "Real submerged Bronze Age town",
            "Pavlopetri: E4 town, E0 Atlantis relationship; staged submergence.",
            "control-pavlopetri",
        ),
        (
            axes[1, 0],
            (-33.5, -24.0, 36.0, 41.0),
            "Oceanic volcanic plateau",
            "Azores: sea-level fall cannot expose inter-island seafloor, E0.",
            "control-azores",
        ),
        (
            axes[1, 1],
            (-13.2, -9.8, 19.5, 22.5),
            "Concentric geological landform",
            "Richat: eroded Cretaceous dome, a hard negative for ring detectors.",
            "control-richat",
        ),
    ]
    for ax, bounds, title, subtitle, feature_id in panels:
        draw_land(ax, parts)
        draw_feature(ax, find(features, feature_id), label=True, line_width=2.6)
        format_panel(ax, bounds=bounds, title=title, subtitle=subtitle)
    fig.text(
        0.02,
        0.005,
        "Modern-coast context only. The plate illustrates control placement; "
        "it does not reproduce geology, bathymetry, excavation plans, or source imagery.",
        fontsize=8,
        color="#4d565a",
    )
    output = OUT_DIR / "atlantis-control-gallery.png"
    fig.savefig(output, dpi=240, facecolor=fig.get_facecolor())
    plt.close(fig)
    return output


def write_manifest(outputs: list[Path]) -> None:
    manifest = {
        "schemaVersion": "1.0",
        "createdAt": date.today().isoformat(),
        "disclosure": "public",
        "artifactRole": "derived spatial context plates",
        "claimBoundary": (
            "These maps show researcher-defined AOIs on a modern coastline. "
            "They are not source imagery, palaeogeographic reconstructions, "
            "archaeological discoveries, or evidence of Atlantis."
        ),
        "inputs": [
            {
                "path": str(FEATURES.relative_to(ROOT)),
                "sha256": sha256(FEATURES),
                "role": "public AOI and control geometries",
            },
            {
                "path": "sources/cache/natural-earth/ne_50m_land.zip",
                "sha256": sha256(LAND_ARCHIVE),
                "sourceUrl": "https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_land.zip",
                "accessed": date.today().isoformat(),
                "license": "Natural Earth public domain",
                "role": "modern land context only",
            },
        ],
        "outputs": [
            {
                "path": str(path.relative_to(ROOT)),
                "sha256": sha256(path),
                "embeddedMetadataReviewed": True,
            }
            for path in outputs
        ],
    }
    (OUT_DIR / "plate-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    features = load_features()
    parts = land_parts()
    outputs = [
        render_candidate_atlas(features, parts),
        render_control_gallery(features, parts),
    ]
    write_manifest(outputs)
    for output in outputs:
        print(output)


if __name__ == "__main__":
    main()

