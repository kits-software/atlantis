from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "spatial" / "atlantis-aoi-features.geojson"
MANIFEST = ROOT / "spatial" / "handoff" / "map-handoff.manifest.json"


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    classifications = {
        str(feature["id"]): {
            "sensitivity": feature["properties"]["sensitivity"],
            "spatialRestriction": feature["properties"]["spatialRestriction"],
        }
        for feature in source["features"]
    }

    for feature in manifest["features"]:
        feature.update(classifications[feature["featureId"]])

    MANIFEST.write_text(
        json.dumps(manifest, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    print(MANIFEST)


if __name__ == "__main__":
    main()

