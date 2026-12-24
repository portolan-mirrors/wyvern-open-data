#!/usr/bin/env python3
"""Write the MapLibre styles in catalog/<collection>/styles/.

    python3 tools/styles.py

Each style reads footprints.pmtiles, which tools/build.py writes. Two layers:
``footprints`` (scene polygons, drawn from zoom 5) and ``centres`` (one point
per scene, drawn below zoom 7, so the scenes are visible at world zoom where a
20 km strip is smaller than a pixel). The browser builds its legend from the
fill layer's ``match`` or ``step`` expression, so every style colours the fill
layer with one, and the circle layer repeats it.

Every match value below was counted in the items before it was written; see
the queries in each collection's AGENTS.md.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "catalog"
ATTRIBUTION = "\u00a9 Wyvern Incorporated, CC BY 4.0"
FALLBACK = "#9e9e9e"

# (collection, style id, name, description, colour expression)
STYLES = [
    (
        "l2a", "by-year", "Scenes by year of capture",
        "Each scene coloured by the year Wyvern captured it.",
        ["match", ["get", "year"], 2024, "#1b9e77", 2025, "#d95f02", 2026, "#7570b3", FALLBACK],
    ),
    (
        "l2a", "spectral-range", "Scenes by spectral range",
        "Standard VNIR: 23 bands from 503 nm to 799 nm (Dragonette-001). "
        "Extended VNIR: 31 bands from 445 nm to 870 nm (Dragonette-002, -003 and -004).",
        ["match", ["get", "spectral_range"],
         "Standard VNIR", "#e7298a", "Extended VNIR", "#66a61e", FALLBACK],
    ),
    (
        "l2a", "cloud-cover", "Scenes by cloud cover",
        "Wyvern's eo:cloud_cover for the scene, in percent: none, under 5, 5 to 15, 15 or more.",
        ["step", ["get", "eo:cloud_cover"], "#2166ac", 0.01, "#92c5de", 5, "#f4a582", 15, "#b2182b"],
    ),
    (
        "l1b", "by-satellite", "Scenes by satellite",
        "Each scene coloured by the Dragonette satellite that captured it.",
        ["match", ["get", "platform"],
         "Dragonette-001", "#a6761d", "Dragonette-002", "#1f78b4", "Dragonette-003", "#e31a1c", FALLBACK],
    ),
    (
        "l1b", "spectral-range", "Scenes by spectral range",
        "Standard VNIR: 23 bands (Dragonette-001). Extended VNIR: 31 bands (Dragonette-002 and -003).",
        ["match", ["get", "spectral_range"],
         "Standard VNIR", "#fb9a99", "Extended VNIR", "#33a02c", FALLBACK],
    ),
]


def style(collection: str, name: str, description: str, colour: list) -> dict:
    return {
        "version": 8,
        "name": name,
        "metadata": {"description": description},
        "sources": {
            "scenes": {
                "type": "vector",
                "url": "pmtiles://../footprints.pmtiles",
                "minzoom": 0,
                "maxzoom": 12,
                "attribution": ATTRIBUTION,
            }
        },
        "layers": [
            {
                "id": "footprints-fill",
                "type": "fill",
                "source": "scenes",
                "source-layer": "footprints",
                "minzoom": 5,
                "paint": {"fill-color": colour, "fill-opacity": 0.35},
            },
            {
                "id": "footprints-outline",
                "type": "line",
                "source": "scenes",
                "source-layer": "footprints",
                "minzoom": 5,
                "paint": {"line-color": colour, "line-width": 1.5},
            },
            {
                "id": "centres",
                "type": "circle",
                "source": "scenes",
                "source-layer": "centres",
                "maxzoom": 7,
                "paint": {
                    "circle-color": colour,
                    "circle-radius": ["interpolate", ["linear"], ["zoom"], 0, 4.5, 6, 7],
                    "circle-stroke-color": "#ffffff",
                    "circle-stroke-width": 1,
                },
            },
        ],
    }


def main() -> None:
    for collection, sid, name, description, colour in STYLES:
        path = CATALOG / collection / "styles" / f"{sid}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(style(collection, name, description, colour), indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
