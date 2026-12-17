#!/usr/bin/env python3

import argparse
import hashlib
import json
import re
import time
import urllib.request
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
LINE_INDEX_RE = re.compile(r"_project-en\.(\d+)")
INSTANCE_INDEX_RE = re.compile(r"_project-en\.(\d+)\.")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class TranslationParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active_depth = 0
        self.active_id: str | None = None
        self.parts: list[str] = []
        self.lines: dict[int, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())
        if tag == "td" and "xtr" in classes:
            self.active_depth = 1
            self.active_id = attributes.get("id")
            self.parts = []
        elif self.active_depth:
            self.active_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if not self.active_depth:
            return
        self.active_depth -= 1
        if self.active_depth == 0:
            match = LINE_INDEX_RE.search(self.active_id or "")
            if match:
                text = " ".join("".join(self.parts).split())
                self.lines[int(match.group(1))] = text
            self.active_id = None
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.active_depth:
            self.parts.append(data)


def fetch(url: str, cache_path: Path) -> bytes:
    if cache_path.exists():
        return cache_path.read_bytes()
    request = urllib.request.Request(url, headers={"User-Agent": "AtlantisEvidenceAudit/1.0 (+public ORACC candidate review)"})
    with urllib.request.urlopen(request, timeout=45) as response:
        data = response.read()
    cache_path.write_bytes(data)
    time.sleep(0.05)
    return data


def evidence_indices(candidate: dict[str, Any]) -> dict[str, set[int]]:
    indices: dict[str, set[int]] = defaultdict(set)
    for family_id, stems in candidate["translationIndexEvidence"].items():
        for stem in stems:
            for instance in stem["instances"]:
                match = INSTANCE_INDEX_RE.search(instance)
                if match:
                    indices[family_id].add(int(match.group(1)))
    return indices


def contexts(
    lines: dict[int, str],
    indices: set[int],
    radius: int,
    retain_text: bool,
) -> list[dict[str, Any]]:
    selected = sorted({line for index in indices for line in range(max(0, index - radius), index + radius + 1) if line in lines})
    groups: list[list[int]] = []
    for line in selected:
        if not groups or line > groups[-1][-1] + 1:
            groups.append([line])
        else:
            groups[-1].append(line)
    output = []
    for group in groups:
        records = []
        for line in group:
            text = lines[line]
            record = {
                "lineIndex": line,
                "textSha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "characterCount": len(text),
            }
            if retain_text:
                record["text"] = text
            records.append(record)
        output.append({"startLineIndex": group[0], "endLineIndex": group[-1], "lines": records})
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scan", type=Path, default=ROOT / "research/phase2/oracc-rinap-relation-scan.json")
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--radius", type=int, default=1)
    parser.add_argument("--retain-text", action="store_true")
    args = parser.parse_args()
    scan = json.loads(args.scan.read_text())
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    packets: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for position, candidate in enumerate(scan["candidates"], start=1):
        qid = candidate["oraccTextId"]
        cache_path = args.cache_dir / f"{qid}.html"
        try:
            html = fetch(candidate["officialUrl"], cache_path)
            page = TranslationParser()
            page.feed(html.decode("utf-8"))
            indices = evidence_indices(candidate)
            packets.append({
                "oraccTextId": qid,
                "project": candidate["project"],
                "cohort": candidate["cohort"],
                "officialUrl": candidate["officialUrl"],
                "catalogue": candidate["catalogue"],
                "matchedFamilies": candidate["matchedFamilies"],
                "familyCount": candidate["familyCount"],
                "pageSha256": hashlib.sha256(html).hexdigest(),
                "translationLineCount": len(page.lines),
                "familyContexts": {
                    family_id: contexts(
                        page.lines,
                        family_indices,
                        args.radius,
                        args.retain_text,
                    )
                    for family_id, family_indices in indices.items()
                },
                "manualTypedJoinReview": {
                    "status": "pending",
                    "samePolity": "unknown",
                    "sameEvent": "unknown",
                    "mechanismCompatible": "unknown",
                    "temporalCompatible": "unknown",
                    "strictJoinedDossier": "unknown",
                    "rejectionReasons": [],
                    "notes": ""
                }
            })
        except Exception as error:
            failures.append({"oraccTextId": qid, "error": f"{type(error).__name__}: {error}"})
        if position % 25 == 0:
            print(f"prepared {position}/{len(scan['candidates'])}", flush=True)
    output = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "scanSha256": sha256(args.scan),
        "status": "review_packets_prepared_manual_typed_join_review_pending",
        "textRetention": "included" if args.retain_text else "hashes_and_line_locators_only",
        "claimBoundary": scan["claimBoundary"],
        "packetCount": len(packets),
        "failureCount": len(failures),
        "failures": failures,
        "packets": packets
    }
    args.out.write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
