from __future__ import annotations

import json
from pathlib import Path
from typing import Callable


AUDIT_SHA256 = "ea83d232e637fd8324f0c9669f225be0e3eef873c4846b642ab04bba51eb1769"
SENSITIVITY_SHA256 = "0cd87d3a972daaa5121f6c9cb0ed4b001a7e7885c2d2a9d1c3efc6e9cb08eb2c"
GRID_SHA256 = "b2a1dfd8d335e30bd335d8cd7732e6d1c6e10426d8847e861b44b91a85255dae"


def validate(root: Path, digest: Callable[[Path], str]) -> list[str]:
    issues: list[str] = []
    phase2 = root / "research" / "phase2"
    audit_path = phase2 / "spartel-so175-independent-summit-audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    sensitivity_path = phase2 / "spartel-so175-vertical-sensitivity.json"
    sensitivity = json.loads(sensitivity_path.read_text(encoding="utf-8"))
    vertical_reference = json.loads((phase2 / "spartel-so175-vertical-reference-audit-2026-08-23.json").read_text(encoding="utf-8"))
    rc2911 = json.loads((phase2 / "spartel-rc2911-summit-catalogue-audit-2026-08-23.json").read_text(encoding="utf-8"))
    inventory = json.loads((phase2 / "spartel-independent-survey-access-audit-2026-08-23.json").read_text(encoding="utf-8"))
    current = json.loads((phase2 / "current-finding.json").read_text(encoding="utf-8"))
    refresh = json.loads((phase2 / "lawful-public-access-refresh-2026-08-23.json").read_text(encoding="utf-8"))
    geojson = json.loads((root / "spatial" / "phase2" / "so175-spartel-summit.geojson").read_text(encoding="utf-8"))
    if digest(audit_path) != AUDIT_SHA256:
        issues.append("SO175 audit: frozen artifact hash drift")
    if digest(sensitivity_path) != SENSITIVITY_SHA256:
        issues.append("SO175 sensitivity: frozen artifact hash drift")
    if audit.get("status") != "supported_independent_summit_crossing_vertical_normalization_unresolved":
        issues.append("SO175 audit: status drift")
    sources = audit.get("sources", {})
    if sources.get("processedGrid", {}).get("fullObjectSha256") != GRID_SHA256:
        issues.append("SO175 audit: full processed-grid hash drift")
    raw = audit.get("rawNavigation", {})
    soundings = raw.get("soundingAudit", {})
    if raw.get("positionCount") != 3594 or float(raw.get("nearestPosition", {}).get("distanceM", 1000)) >= 100:
        issues.append("SO175 audit: raw summit-crossing navigation drift")
    if soundings.get("positiveDepthPositiveRangeSoundings") != 606534 or soundings.get("zeroDepthZeroRangePlaceholders") != 15:
        issues.append("SO175 audit: legacy depth denominator drift")
    if soundings.get("positiveSoundingsWithin500M") != 606534 or soundings.get("positiveSoundingsWithin1000M") != 606534:
        issues.append("SO175 audit: raw summit-envelope sounding coverage drift")
    outlier = soundings.get("shallowestRawPositiveRangeRecord", {})
    if outlier.get("encodedWaterLineDepthM") != 16.07 or outlier.get("detectionMode") != "phase":
        issues.append("SO175 audit: disclosed raw-outlier control drift")
    grid = audit.get("processedGrid", {})
    if grid.get("nominal500M", {}).get("finiteNodeCount") != 291 or grid.get("robust1000M", {}).get("finiteNodeCount") != 712:
        issues.append("SO175 audit: finite-node denominator drift")
    thresholds = grid.get("emergenceSensitivity", [])
    observed = [(item.get("relativeSeaLevelM"), item.get("emergentNodeCount"), item.get("componentCount8Neighbor")) for item in thresholds]
    if observed != [(-55.0, 0, 0), (-60.0, 1, 1), (-65.0, 17, 3)]:
        issues.append("SO175 audit: threshold or component result drift")
    sensitivity_denominator = sensitivity.get("denominator", {})
    raw_denominator = sensitivity_denominator.get("rawAndComponent", {})
    complete_denominator = sensitivity_denominator.get("completeThreeByThree", {})
    if raw_denominator.get("searched") != 712 or raw_denominator.get("unsearchable") != 0:
        issues.append("SO175 sensitivity: raw/component denominator drift")
    if complete_denominator.get("searched") != 621 or complete_denominator.get("unsearchable") != 91:
        issues.append("SO175 sensitivity: complete-neighborhood denominator drift")
    zero = {item.get("relativeSeaLevelM"): item for item in sensitivity.get("zeroOffsetMorphology", [])}
    if zero.get(-60.0, {}).get("minimumTwoCellComponent", {}).get("nodeCount") != 0 or zero.get(-60.0, {}).get("fullThreeByThreeMedian", {}).get("nodeCount") != 0:
        issues.append("SO175 sensitivity: minus-60 morphology drift")
    if zero.get(-65.0, {}).get("minimumTwoCellComponent", {}).get("nodeCount") != 16 or zero.get(-65.0, {}).get("fullThreeByThreeMedian", {}).get("nodeCount") != 11 or zero.get(-65.0, {}).get("fullThreeByThreeCore", {}).get("nodeCount") != 0:
        issues.append("SO175 sensitivity: minus-65 morphology drift")
    raw_offsets = sensitivity.get("criticalUniformOffsetByControlM", {}).get("rawCell", {})
    if raw_offsets != {"-55": 2.9375, "-60": -2.0625, "-65": -7.0625}:
        issues.append("SO175 sensitivity: critical raw-offset drift")
    residual = sensitivity.get("meteorologicalResidual", {})
    if residual.get("standardName") != "sea_surface_height_correction_due_to_air_pressure_and_wind_at_high_frequency" or "not astronomical tide" not in residual.get("claimBoundary", ""):
        issues.append("SO175 sensitivity: HAMSOM role drift")
    tarifa = sensitivity.get("observedSeaLevelAvailability", {})
    if tarifa.get("public2003MonthEntries") != ["01"] or tarifa.get("december15ObservedRecordFound") is not False or "current-public-route" not in tarifa.get("claimBoundary", ""):
        issues.append("SO175 sensitivity: Tarifa public-route silence drift")
    if sensitivity.get("decision", {}).get("absoluteThresholdClassificationResolved") is not False or sensitivity.get("decision", {}).get("atlantisEstablished") is not False:
        issues.append("SO175 sensitivity: vertical or Atlantis decision drift")
    decision = audit.get("decision", {})
    if decision.get("summitEnvelopeMeasured") is not True or decision.get("atlantisEstablished") is not False:
        issues.append("SO175 audit: coverage or Atlantis decision drift")
    families = {item.get("id"): item for item in inventory.get("originFamilies", [])}
    if families.get("OF-SPARTEL-SO175-EM120-2003", {}).get("summitEvidence", {}).get("state") != "measurement_supported":
        issues.append("Spartel survey access audit: SO175 measurement status drift")
    if families.get("OF-SPARTEL-RC2911-SEABEAM-1988", {}).get("summitEvidence", {}).get("state") != "catalogue_summit_non_observation":
        issues.append("Spartel survey access audit: RC2911 summit reversal drift")
    rc_result = rc2911.get("summitQueries", [{}])[0].get("response", {})
    if rc_result.get("pointCount") != 0 or rc2911.get("generalizedGeometryReversal", {}).get("status") != "false_positive_display_geometry":
        issues.append("RC2911 audit: catalogue zero or geometry reversal drift")
    products = {item.get("version"): item for item in vertical_reference.get("publishedProducts", [])}
    v2 = products.get("v2", {}).get("oneKilometreAudit", {})
    if (v2.get("finiteCells"), v2.get("atOrAboveMinus55"), v2.get("atOrAboveMinus60"), v2.get("atOrAboveMinus65"), v2.get("minus65FullThreeByThreeCoreCells")) != (496, 0, 1, 15, 0):
        issues.append("SO175 v2 vertical-reference sensitivity drift")
    vertical_decision = vertical_reference.get("decision", {})
    if vertical_decision.get("absoluteMinus55Class") != "unknown" or vertical_decision.get("atlantisEstablished") is not False:
        issues.append("SO175 v2 absolute-datum or Atlantis decision drift")
    if refresh.get("decisions", {}).get("independentPublicSpartelSummitMeasurementFound") is not True or refresh.get("decisions", {}).get("exactSpartelSummitResolved") is not False:
        issues.append("Public-access refresh: SO175 coverage or vertical-resolution decision drift")
    current_so175 = current.get("spartel_public_data_refresh", {}).get("so175_independent_summit_test", {})
    if current_so175.get("independent_of_ew0107_gmrt") is not True or current_so175.get("claim_boundary") is None:
        issues.append("Current finding: SO175 independence or claim boundary drift")
    current_sensitivity = current_so175.get("vertical_morphology_sensitivity", {})
    if current_sensitivity.get("minus_60m", {}).get("two_cell_nodes") != 0 or current_sensitivity.get("complete_3x3_denominator", {}).get("unsearchable") != 91:
        issues.append("Current finding: SO175 sensitivity integration drift")
    current_v2 = current.get("spartel_public_data_refresh", {}).get("so175_v2_vertical_reference_sensitivity", {})
    current_rc = current.get("spartel_public_data_refresh", {}).get("rc2911_summit_catalogue_reversal", {})
    if current_v2.get("minus_55m_nodes") != 0 or current_v2.get("same_acquisition_vote_as_v1") is not True:
        issues.append("Current finding: SO175 v2 integration drift")
    if current_rc.get("status") != "current_ncei_catalogue_zero_points_in_enclosing_rectangle":
        issues.append("Current finding: RC2911 summit reversal integration drift")
    roles = [feature.get("properties", {}).get("role") for feature in geojson.get("features", [])]
    if roles.count("nominal_published_high") != 1 or roles.count("nearest_raw_position") != 1 or roles.count("emergent_grid_node") != 18:
        issues.append("SO175 GeoJSON: frozen role inventory drift")
    return issues
