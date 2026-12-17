from __future__ import annotations

import argparse
import itertools
import json
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STRUCTURAL = ROOT / "research/phase2/matched-structural-controls.json"
TRANSMISSION = ROOT / "research/phase2/pre-platonic-transmission-matrix.json"


def structural_score(features: list[str], controls: list[dict]) -> dict:
    columns = list(zip(*(control["vector"] for control in controls)))
    exact = sum(any(value == "E" for value in column) for column in columns)
    soft = sum(any(value in {"E", "S"} for value in column) for column in columns)
    weighted = sum(
        max({"E": 1.0, "S": 0.5, "U": 0.0, "N": 0.0}[value] for value in column)
        for column in columns
    )
    return {
        "exact_union": exact,
        "exact_or_similar_union": soft,
        "weighted_union": weighted,
        "uncovered_exact": [
            features[index]
            for index, column in enumerate(columns)
            if not any(value == "E" for value in column)
        ],
    }


def summarize(values: list[float], named: float, include_equal: bool) -> dict:
    summary = {
        "named": named,
        "minimum": min(values),
        "median": statistics.median(values),
        "maximum": max(values),
        "equal_or_greater_count": sum(value >= named for value in values),
        "combination_count": len(values),
        "descriptive_tail_fraction": sum(value >= named for value in values)
        / len(values),
    }
    if include_equal:
        summary["equal_count"] = sum(value == named for value in values)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "research/phase2/formal-textual-discriminator.json",
    )
    args = parser.parse_args()

    structural = json.loads(STRUCTURAL.read_text(encoding="utf-8"))
    features = structural["features"]
    controls = [
        control
        for control in structural["controls"]
        if control["availability"] == "securely_pre_platonic"
    ]
    by_id = {control["id"]: control for control in controls}
    named_ids = [
        "homeric-phaeacia",
        "herodotus-ecbatana",
        "persian-war-memory",
        "thucydides-orobiae-atalante",
    ]
    named_score = structural_score(
        features, [by_id[control_id] for control_id in named_ids]
    )

    four_sets = []
    for combination in itertools.combinations(controls, 4):
        score = structural_score(features, list(combination))
        four_sets.append(
            {"ids": [control["id"] for control in combination], **score}
        )

    all_subset_summary = {}
    for field in ("exact_union", "exact_or_similar_union", "weighted_union"):
        all_subset_summary[field] = summarize(
            [record[field] for record in four_sets],
            named_score[field],
            include_equal=True,
        )

    source_families = {
        "homeric-phaeacia": "Homeric",
        "thucydides-minos": "Thucydides",
        "herodotus-ecbatana": "Herodotus",
        "persian-war-memory": "Aeschylus-Persian",
        "herodotus-potidaea": "Herodotus",
        "deucalion-flood": "Pindar",
        "homeric-achaean-wall": "Homeric",
        "thucydides-orobiae-atalante": "Thucydides",
        "thucydides-melos": "Thucydides",
    }
    independent_sets = [
        record
        for record in four_sets
        if len({source_families[control_id] for control_id in record["ids"]}) == 4
    ]
    independent_summary = {}
    for field in ("exact_union", "exact_or_similar_union", "weighted_union"):
        independent_summary[field] = summarize(
            [record[field] for record in independent_sets],
            named_score[field],
            include_equal=False,
        )

    leave_one_out = {
        dropped: structural_score(
            features,
            [
                by_id[control_id]
                for control_id in named_ids
                if control_id != dropped
            ],
        )
        for dropped in named_ids
    }

    minimal_cover = {}
    for field, target in (
        ("exact_union", len(features)),
        ("exact_or_similar_union", len(features)),
    ):
        for size in range(1, len(controls) + 1):
            hits = [
                [control["id"] for control in combination]
                for combination in itertools.combinations(controls, size)
                if structural_score(features, list(combination))[field] == target
            ]
            if hits:
                minimal_cover[field] = {
                    "size": size,
                    "combination_count": len(hits),
                    "examples": hits[:5],
                }
                break

    transmission = json.loads(TRANSMISSION.read_text(encoding="utf-8"))
    transmission_features = transmission["features"]
    high_specificity = set(transmission_features[5:])
    witnesses = transmission["witnesses"]
    if len({row["id"] for row in witnesses}) != len(witnesses) or any(
        len(row["vector"]) != len(transmission_features)
        or not set(row["vector"]) <= transmission["codes"].keys()
        for row in witnesses
    ):
        raise ValueError("Invalid transmission matrix identifiers or feature vectors")
    # A title reconstructed from a scholion cannot count as a word on the papyrus.
    attribution_only = [w for w in witnesses if w.get("transmission_status") == "attribution_only"]
    secure = [
        w for w in witnesses if w not in attribution_only
        and w["id"] not in {"plato-target", "periplus-of-hanno-1-8"}
    ]
    western_seed = {
        "atlas_or_atlantic_name",
        "beyond_pillars_or_outer_ocean",
        "western_island",
        "gadeira_tartessos_lixus_geography",
    }
    western = []
    for witness in secure:
        present = {
            feature
            for feature, code in zip(transmission_features, witness["vector"])
            if code == "P"
        }
        if present & western_seed:
            western.append(witness)

    western_union = {
        feature
        for witness in western
        for feature, code in zip(transmission_features, witness["vector"])
        if code == "P"
    }
    hanno = next(
        witness
        for witness in transmission["witnesses"]
        if witness["id"] == "periplus-of-hanno-1-8"
    )
    hanno_present = {
        feature
        for feature, code in zip(transmission_features, hanno["vector"])
        if code == "P"
    }
    western_scores = []
    for witness in western:
        present = [
            feature
            for feature, code in zip(transmission_features, witness["vector"])
            if code == "P"
        ]
        western_scores.append(
            {
                "id": witness["id"],
                "present_count": len(present),
                "high_specificity_present_count": len(
                    set(present) & high_specificity
                ),
                "present": present,
            }
        )

    result = {
        "schema_version": "1.0.0",
        "as_of": "2026-12-12",
        "goal_status": "active",
        "goal_complete": False,
        "claim_boundary": (
            "This deterministic pilot uses previously selected and manually "
            "coded controls. Tail fractions are descriptive, not confirmatory "
            "p-values; selection and coding were not blinded."
        ),
        "inputs": {
            "structural": str(STRUCTURAL.relative_to(ROOT)),
            "transmission": str(TRANSMISSION.relative_to(ROOT)),
        },
        "named_composite": {
            "ids": named_ids,
            "score": named_score,
            "leave_one_out": leave_one_out,
        },
        "all_four_source_subsets": all_subset_summary,
        "four_subsets_blocked_to_distinct_source_families": {
            "family_assignment": source_families,
            "summary": independent_summary,
        },
        "minimal_cover": minimal_cover,
        "western_source_family": {
            "attribution_only_exclusions": [w["id"] for w in attribution_only],
            "unit": "Selected passage group. Several groups belong to one work.",
            "secure_witness_ids": [witness["id"] for witness in western],
            "maximum_present_in_one_witness": max(
                record["present_count"] for record in western_scores
            ),
            "maximum_high_specificity_in_one_witness": max(
                record["high_specificity_present_count"]
                for record in western_scores
            ),
            "secure_union_present": sorted(western_union),
            "secure_union_high_specificity_present": sorted(
                western_union & high_specificity
            ),
            "hanno_date_uncertain_sensitivity_union_present": sorted(
                western_union | hanno_present
            ),
            "hanno_date_uncertain_sensitivity_high_specificity_present": sorted(
                (western_union | hanno_present) & high_specificity
            ),
            "unitary_witness_scores": sorted(
                western_scores,
                key=lambda record: (-record["present_count"], record["id"]),
            ),
        },
        "decision": {
            "unitary_western_source": "strongly_weakened",
            "broader_greek_composite": "leading_inherited_material_model",
            "literary_null": "not_rejected",
            "atlantis_found": False,
        },
        "next_test": (
            "The target, exact witness/control CTS units, source lineages, seeded "
            "controls, and ten-group relation protocol are frozen. Review the "
            "existing metadata-masked Greek packets for leakage, seal independent packet "
            "orders, and only then run relation, coreference, and temporal-causal "
            "passes with qualified Greek-competent human or genuinely independent "
            "validation before any confirmatory claim."
        ),
        "fieldwork_authorized": False,
    }
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(args.output)


if __name__ == "__main__":
    main()
