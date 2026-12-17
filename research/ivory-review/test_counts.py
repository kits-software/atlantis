"""Reconcile reported ivory entries, preserving the units used in the paper."""
import json
from itertools import product
from math import comb
from pathlib import Path

# Tuple columns follow Table 4. Rows are labels as printed, without deduplication.
# Numeric strings in the first five groups are Elf identifiers from Table 2.
# An x counts an item mentioned only in the accompanying discussion.
groups = {
    "IES 402": ([], [766, 767, 768, 769, 770], []),
    "PP4": ([], [1466, 1470, 1729, 1730, 1731], [1064]),
    "Montelirio tholos": ([], [], [1727, 1728]),
    "Matarrubilla": ([154, 448, 449, 153, 153, 157], [151, 450, 450, 450, 452, 444], []),
    "Señorío de Guzmán": ([102], [], []),
    "Cueva Antoniana": ([], [], ["x", "x"]),
    "Los Algarbes": (["x"], ["x"], []),
}
early, late = (0, 10, 5), (8, 7, 0)
counts = {name: tuple(map(len, labels)) for name, labels in groups.items()}


def totals(subset):
    return tuple(sum(counts[key][i] for key in subset) for i in range(3))


def reconcile():
    matches = []
    for assignment in product((False, True), repeat=len(groups)):
        a = [g for g, first in zip(groups, assignment) if first]
        b = [g for g in groups if g not in a]
        if totals(a) == early and totals(b) == late:
            matches.append(dict(early=a, late=b))
    return matches


def pairs():
    # 2018 Table 3 gives measurements with one standard uncertainty each.
    # This two-observation equality test measures analytical scatter only.
    raw = {"radiocarbon_BP": ((4072, 27), (4131, 30)),
           "carbon_per_mille": ((-21.3, .2), (-20.2, .2)),
           "nitrogen_per_mille": ((7.6, .3), (9., .3))}
    results = {}
    for key, ((a, u), (b, v)) in raw.items():
        results[key] = {"OxA-28285": [a, u], "OxA-30382": [b, v],
                        "difference": round(b - a, 2),
                        "T": round((b - a)**2 / (u*u + v*v), 1)}
    return results


def main():
    matches = reconcile()
    # Relax only the grouping assumption. With 17 Asian labels and ten early
    # places, k of the first ten rows can be early, with 10-k from the other 7.
    split = {k: comb(10, k) * comb(7, 10-k) for k in range(3, 11)}
    isotope = pairs()
    assert totals(groups) == (8, 17, 5)
    assert len(matches) == 1 and matches[0]["early"] == [
        "IES 402", "PP4", "Montelirio tholos", "Cueva Antoniana"]
    assert sum(split.values()) == comb(17, 10) == 19448
    assert [v["T"] for v in isotope.values()] == [2.1, 15.1, 10.9]
    result = {
        "input": "García Sanjuán et al. 2013, Tables 2 & 4 and pp. 626–627",
        "columns": ["E. antiquus", "E. maximus", "Loxodonta"],
        "countUnit": "entries, allowing repeated printed labels",
        "groups": groups, "counts": counts, "early": early, "late": late,
        "intactAllocationsTried": 2 ** len(groups), "matchingAllocations": matches,
        "splitRowCountByNumberOfTenFromIESAndPP4": split,
        "independentRowCombinations": sum(split.values()),
        "limitations": "Assumes the same pool. Splits ignore archaeological dates. No animal or shipment counts.",
        "datingSource": "García Sanjuán et al. 2018, Table 3, 402/403",
        "reportedComparisonThreshold": 3.8, "pairChecks": isotope,
        "withinTuskExample": "de Flamingh et al. 2021 Table S4, B6082 at 14 and 6 mm",
        "carbonNitrogenPerMille": [[-22.4, 6.8], [-18.7, 8.3]],
    }
    Path(__file__).with_name("counts.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
    print(matches, sum(split.values()), [v["T"] for v in isotope.values()])


if __name__ == "__main__":
    main()
