"""Cross-check evidence claims that depend on several differently scoped records."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from validate_water import validate_water


def validate(root: Path, ledger: dict, report: dict) -> list[str]:
    try:
        return _validate(root, ledger, report)
    except (OSError, KeyError, TypeError, ValueError, IndexError, AttributeError) as exc:
        return [f"western evidence: incomplete input: {exc}"]


def _validate(root: Path, ledger: dict, report: dict) -> list[str]:
    phase = root / "research/phase2"
    issues = []

    def data(name):
        return json.loads((phase / f"{name}.json").read_text(encoding="utf-8"))

    def check(condition, message):
        if not condition:
            issues.append("western evidence: " + message)

    validate_water(phase, data, check, report)
    findings = data("current-finding")["epistemic_audit"]
    cc = data("current-finding")["cartare"]
    cl, ca = data("cartare-ledger"), data("cartare-audit")
    cr = {row["claimId"]:row for row in ca["claimResults"]}
    serial = json.dumps(cl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ca["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ca["gate"] == "pass" and ca["toolFiles"] == report["toolFiles"]
          and ca["summary"]["error"] == ca["summary"]["warning"] == 0
          and len(cr) == len(cl["claims"]) == len(ca["claimResults"]) == 10
          and {row["id"]: row["state"] for row in cl["claims"]}
          == {k: v["declaredState"] for k, v in cr.items()}
          and cl["completion"]["asserted"] is False
          and cr["identity"]["declaredState"] == cc["identity"] == "not-supported"
          and cr["nora"]["declaredState"] == cc["nora"] == "not-supported"
          and cr["legacy"]["originFamilyCount"] == 1
          and cr["loss"]["declaredState"] == "not-supported", "Cartare: chronology or identity drift")
    cm, cd = data("cartare-map"), data("cartare-dates")
    crd, crr = data("cartare-design"), data("cartare-robustness")
    check(crr["resultSha256"] == crd["sha256"] == hashlib.sha256((phase/"cartare-dates.json").read_bytes()).hexdigest()
          and crr["designSha256"] == hashlib.sha256((phase/"cartare-design.json").read_bytes()).hexdigest()
          and crr["classification"] == "compatible-not-unique" and crr["gate"] == "pass",
          "La Algaida: older calibration curves no longer comparable")
    check(cd["inputSha256"] == cm["inputSha256"] == hashlib.sha256((phase/"cartare-inputs.json").read_bytes()).hexdigest()
          and [k for k,v in cm["references"].items() if not v["inside"]] == cc["cores_outside"] == ["A2","A3"]
          and len(cd["legacy"]) == cc["legacy_shells"] == 6 and len(cd["results"]) == 14
          and cd["fitDiagnostic"]["Marine13"]["withinThreeYears"] == 12
          and cd["fitDiagnostic"]["Marine20"]["withinTenYears"] == 0, "La Algaida: coverage or date mismatch")
    draw = data("discovery-001-draw")
    pool = data("discovery-001-pool")["pool"]
    check(draw["poolSha256"] == hashlib.sha256((phase/"discovery-001-pool.json").read_bytes()).hexdigest()
          and len(set(pool)) == 8 and int(draw["seed"],16)%8 == draw["index"] == 6
          and pool[6] == draw["selected"] and cc["exploratory_draw"] == draw["id"] == "D001",
          "Discovery 001: pool or draw changed")
    mc = data("current-finding")["marcellus"]
    ml, ma = data("marcellus-ledger"), data("marcellus-audit")
    mr = {row["claimId"]: row for row in ma["claimResults"]}
    serial = json.dumps(ml, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ma["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ma["gate"] == "pass" and ma["toolFiles"] == report["toolFiles"]
          and ma["summary"]["error"] == ma["summary"]["warning"] == 0
          and len(mr) == len(ml["claims"]) == len(ma["claimResults"]) == 10
          and {row["id"]: row["state"] for row in ml["claims"]}
          == {k: v["declaredState"] for k, v in mr.items()}
          and ml["completion"]["asserted"] is False
          and mr["identity"]["declaredState"] == mc["identity"] == "not-supported"
          and mr["prior"]["declaredState"] == "unknown"
          and all(mr[k]["declaredState"] == "contradicted" for k in ("scholion", "stable", "table")),
          "Marcellus: duplicate report or ungrounded identification")
    ms, md = data("marcellus-sizes"), data("marcellus-dates")
    for kind, status in (("coast", "model-sensitive"), ("all", "inconclusive-empty-run")):
        name = "marcellus-"+kind
        result, design = data(name+"-robustness"), data(name+"-design")
        check(result["resultSha256"] == design["sha256"]
              == hashlib.sha256((phase/"marcellus-sizes.json").read_bytes()).hexdigest()
              and result["designSha256"] == hashlib.sha256((phase/(name+"-design.json")).read_bytes()).hexdigest()
              and result["classification"] == mc[kind] == status and result["gate"] == "pass"
              and len(ms["tested"]) == result["testedCount"] == 41, "Marcellus: scope or scenario drift")
    check(md["publishedTable2"]["n"] == 322 and md["screen"]["mixed13"]["n"] == 141
          and md["screen"]["mixed13"]["thresholds"]["440"]["aboveHalf"] == 1
          and md["screen"]["mixed33"]["thresholds"]["440"]["aboveHalf"] == 0
          and all(sum(v["counts"].values()) == 319 for v in md["bySection"].values()),
          "Gran Canaria: date scope or unresolved assay count changed")
    rc = data("current-finding")["river_test"]
    rl, ra = data("river-ledger"), data("river-audit")
    rr = {row["claimId"]: row for row in ra["claimResults"]}
    serial = json.dumps(rl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ra["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ra["gate"] == "pass" and ra["toolFiles"] == report["toolFiles"]
          and ra["summary"]["error"] == ra["summary"]["warning"] == 0
          and len(rr) == len(rl["claims"]) == len(ra["claimResults"]) == 10
          and {row["id"]: row["state"] for row in rl["claims"]}
          == {k: v["declaredState"] for k, v in rr.items()}
          and rl["completion"]["asserted"] is False
          and rr["caption"]["silenceStrength"] == rc["caption_silence"] == "weak"
          and rr["identity"]["declaredState"] == rc["identity"] == "not-supported"
          and rr["plateau"]["declaredState"] == "supported"
          and all(rr[k]["declaredState"] == "contradicted" for k in ("unique", "order", "summit")),
          "River names: scope, silence or physical controls overstated")
    rg, rd, rt = (data("river-"+k) for k in ("grid", "design", "robustness"))
    check(rd["sha256"] == rt["resultSha256"] == hashlib.sha256((phase/"river-grid.json").read_bytes()).hexdigest()
          and rt["designSha256"] == hashlib.sha256((phase/"river-design.json").read_bytes()).hexdigest()
          and rt["gate"] == "pass" and rt["classification"] == rc["alignment"] == "compatible-not-unique"
          and rg["comparison"]["fits"] == rg["noCrossChapterWindows"]["fits"]
          and rg["modern"]["northToSouth"] == ["massa", "noun", "draa"]
          and not rg["caption"]["hits"] and len(rg["rows"]) == 47,
          "River comparison lost its denominator or changed its reading")
    rh = data("river-hydro")
    check(rh["inputs"]["sha256"] == hashlib.sha256((phase/"river-hydro-inputs.json").read_bytes()).hexdigest()
          and set(rh["levels"]) == {"06", "08"}
          and all(not row["fakoSummit"]["inOpenNigerBasin"] and row["marxRepresentative"]["inOpenNigerBasin"]
                  and row["fakoSummit"]["distanceToOpenNigerBasinKm"] == rc["summit_km"] == 201.3
                  and row["mountainEnvelope"]["distanceToOpenNigerBasinKm"] == rc["rectangle_km"] == 165.2
                  for row in rh["levels"].values()), "River catchment controls changed")
    ac = data("current-finding")["atlas_notice"]
    al, aa = data("atlas-ledger"), data("atlas-audit")
    ar = {row["claimId"]: row for row in aa["claimResults"]}
    serial = json.dumps(al, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(aa["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and aa["gate"] == "pass" and aa["toolFiles"] == report["toolFiles"]
          and aa["summary"]["error"] == aa["summary"]["warning"] == 0
          and len(ar) == len(al["claims"]) == len(aa["claimResults"]) == 17
          and {row["id"]: row["state"] for row in al["claims"]}
          == {k: v["declaredState"] for k, v in ar.items()}
          and al["completion"]["asserted"] is False
          and ar["identity"]["declaredState"] == ac["identity"] == "not-supported"
          and ar["volcano"]["declaredState"] == ar["excluded"]["declaredState"] == "contradicted"
          and all(ar[k]["originFamilyCount"] == 1 for k in ("printed", "volcano", "distance", "shells")),
          "Pliny: island, eruption or assay lineages overstated")
    ag = data("atlas-grid")
    for tag, key, status in [("atlas", "coastal", "inconclusive-empty-run"),
                             ("atlas-inland", "mandron_max", "compatible-not-unique")]:
        design, result = data(tag+"-design"), data(tag+"-robustness")
        check(result["resultSha256"] == design["sha256"]
              == hashlib.sha256((phase/"atlas-grid.json").read_bytes()).hexdigest()
              and result["designSha256"] == hashlib.sha256((phase/(tag+"-design.json")).read_bytes()).hexdigest()
              and result["classification"] == ac[key] == status and result["gate"] == "pass",
              f"Atlas comparison lost its scope: {tag}")
    runs = [fits for site in ag["screen"].values() for trial in site["trials"]
            for day in trial["days"].values() for fits in day["survivesBySpeed"].values()]
    lobos = data("atlas-crosswalk")["lobosVsTable6"]
    check(ag["inputSha256"] == hashlib.sha256((phase/"atlas-inputs.json").read_bytes()).hexdigest()
          and len(runs) == ac["coastal_runs"] == 160 and not any(runs)
          and len(set(ag["tested"])) == ac["other_entries"] == 9 and "L94" not in ag["tested"]
          and all("L100" in s["inlandMaxCape"]["L26"]["moving2"]["radialFit"]
                  and not s["inlandMaxCape"]["L26"]["fixed2"]["radialFit"] for s in ag["screen"].values())
          and lobos["Beta-510610"]["phaseModel"] is ac["beta_510610_included"] is False
          and {lab for lab, row in lobos.items() if row["phaseModel"]}
          == {r["lab_id"] for r in data("atlas-offsets")["assays"]}
          and sum(row["phaseModel"] for row in lobos.values()) == ac["lobos_inputs"] == 5,
          "Atlas: failed coastal fit, inland alternatives or Lobos inclusion changed")
    kc = data("current-finding")["kerne_check"]
    kl, ka = data("kerne-ledger"), data("kerne-audit")
    kr = {row["claimId"]: row for row in ka["claimResults"]}
    serial = json.dumps(kl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ka["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ka["gate"] == "pass" and ka["toolFiles"] == report["toolFiles"]
          and ka["summary"]["error"] == ka["summary"]["warning"] == 0
          and len(kr) == len(kl["claims"]) == len(ka["claimResults"]) == 17
          and {row["id"]: row["state"] for row in kl["claims"]}
          == {k: v["declaredState"] for k, v in kr.items()}
          and kl["completion"]["asserted"] is False
          and kr["another"]["declaredState"] == kc["pliny_equates_islands"] == "contradicted"
          and kr["city"]["declaredState"] == kc["diodorus_city_disappears_in_quake"] == "contradicted"
          and kr["authority"]["declaredState"] == kc["prior_text"] == "unknown"
          and kr["identity"]["declaredState"] == kc["identity"] == "not-supported"
          and all(kr[k]["originFamilyCount"] == 1 for k in ("changes", "seeds", "unit", "ordering")),
          "Kerne: conflated witnesses, referents or chronology")
    kd, ks, km = data("kerne-sensitivity"), data("kerne-robustness"), data("kerne-routes")
    check(km["inputSha256"] == data("kerne-readings")["inputSha256"]
          == hashlib.sha256((phase / "kerne-inputs.json").read_bytes()).hexdigest()
          and ks["designSha256"] == hashlib.sha256((phase / "kerne-sensitivity.json").read_bytes()).hexdigest()
          and ks["resultSha256"] == kd["sha256"]
          == hashlib.sha256((phase / "kerne-routes.json").read_bytes()).hexdigest()
          and ks["gate"] == "pass" and ks["classification"] == kc["nearest_distance"] == "model-sensitive"
          and len(ks["runs"]) == kc["runs"] == 24 and ks["targetFitChanges"]
          and len(km["nearestDistanceOnly"]) == 4
          and all(r["equal"]["nearest"] == r["SkylaxRatio"]["nearest"] == ["herne"]
                  and r["Skylax1"]["nearest"] == r["Skylax2"]["nearest"] == ["mogador"]
                  for r in km["nearestDistanceOnly"].values())
          and all(0.04 < data("kerne-ages")["curves"][name]["pairwise_mass"]["upper_younger"] < 0.05
                  for name in ("IntCal20", "IntCal13")),
          "Kerne: proxy ranking or assumptions about the Mogador samples changed")
    hel = data("current-finding")["helike_check"]
    hl, ha = data("helike-ledger"), data("helike-audit")
    hr = {row["claimId"]: row for row in ha["claimResults"]}
    serial = json.dumps(hl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ha["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ha["gate"] == "pass" and ha["toolFiles"] == report["toolFiles"]
          and ha["summary"]["error"] == ha["summary"]["warning"] == 0
          and len(hr) == len(hl["claims"]) == len(ha["claimResults"]) == 17
          and {row["id"]: row["state"] for row in hl["claims"]}
          == {k: v["declaredState"] for k, v in hr.items()}
          and hl["completion"]["asserted"] is False
          and hr["plato"]["silenceStrength"] == hel["explicit_name_silence"] == "weak"
          and hr["bed"]["silenceStrength"] == hel["bed_silence"] == "weak"
          and hr["grid"]["originFamilyCount"] == hr["region"]["originFamilyCount"] == 1
          and hr["flood"]["declaredState"] == hel["single_wave"] == "not-supported"
          and hr["identity"]["declaredState"] == hel["source_for_plato"] == "not-supported",
          "Helike claims exceed search capability, measurement lineage or attribution")
    hm, hs, hd = data("helike-model"), data("helike-robustness"), data("helike-sensitivity")
    check(hm["inputSha256"] == data("helike-text")["inputSha256"]
          == hashlib.sha256((phase / "helike-inputs.json").read_bytes()).hexdigest()
          and hs["designSha256"] == hashlib.sha256((phase / "helike-sensitivity.json").read_bytes()).hexdigest()
          and hs["resultSha256"] == hd["sha256"]
          == hashlib.sha256((phase / "helike-model.json").read_bytes()).hexdigest()
          and hs["gate"] == "pass" and hs["classification"] == hel["common_rate_373"] == "model-sensitive"
          and hel["selects_373"] is False and hd["target"] == hs["target"] == -373
          and len(hs["runs"]) == 4 and [r["targetFits"] for r in hs["runs"]] == [False, True]*2
          and all(r["rivalFits"] for r in hs["runs"])
          and set(hm["curves"]) == {"IntCal13", "IntCal20"}
          and all(len(row["assays"]) == hel["calibrated_samples"] == 8 and row["height15379mm"] == 200
                  and -373 in row["feasible"]["ordered1And8"] and not row["feasible"]["ordered22Control"]
                  and row["feasible"]["sameRateBoth"] == [-300, -250, -200, -150]
                  and -373 in row["sensitivity99"]["sameRateBoth"] for row in hm["curves"].values()),
          "Helike sensitivity is not a unique event date")
    passage = data("current-finding")["passage_change"]
    pl, pa = data("passage-ledger"), data("passage-audit")
    verdicts = {r["claimId"]: r for r in pa["claimResults"]}
    serial = json.dumps(pl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(pa["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and pa["gate"] == "pass" and pa["toolFiles"] == report["toolFiles"]
          and pa["summary"]["error"] == pa["summary"]["warning"] == 0
          and len(verdicts) == len(pl["claims"]) == len(pa["claimResults"]) == 18
          and pl["completion"]["asserted"] is False
          and {row["id"]: row["state"] for row in pl["claims"]}
          == {k: v["declaredState"] for k, v in verdicts.items()}
          and verdicts["expedition"]["directKeyedFamilyCount"] == passage["egypt_operations_direct_families"] == 2
          and verdicts["parcel"]["originFamilyCount"] == 1
          and verdicts["drill"]["declaredState"] == passage["bore_location"] == "unknown"
          and verdicts["identity"]["declaredState"] == passage["specific_source"] == "not-supported",
          "passage claims exceed sources or do not match their audit")
    pg, pe = data("passage-greek"), data("passage-check")
    pairs = pe["poem"]["pairsByMaxLabelDifference"]
    check(pg["inputSha256"] == pe["inputSha256"] == hashlib.sha256((phase / "passage-inputs.json").read_bytes()).hexdigest()
          and sum(v[0] for v in pg["panels"].values()) == passage["greek_files"] == 255
          and sum(v[1] for v in pg["panels"].values()) == 2629309
          and [r[3] for r in pg["found"] if r[1] == "few"] == passage["few_of_many"] == ["1.110.1", "3.112.8", "7.87.6"]
          and pe["samianLine1"]["egyptStemSupplied"] is True
          and pe["poem"]["mudLexemesOnly"] == [192, 210, 365, 409]
          and [len(pairs[w].get("gadir", [])) for w in ("50", "100")] == passage["gadir_mud_pairs_50_100"] == [0, 6]
          and [d["notice"] for d in pe["municipal"]] == [9978, 115]
          and all(d["planningAddresses"] == ["Desamparados 6", "Desamparados 8", passage["planning_alias"]]
                  and d["boreholeId"] is d["ceramicAge"] is None for d in pe["municipal"])
          and passage["planning_alias"] == "Arbolí 31",
          "check Greek attribution, Latin distance, restored title or planning boundary")
    crossing = data("current-finding")["cadiz_crossing"]
    cc, cl, ca = data("cadiz-check"), data("cadiz-ledger"), data("cadiz-audit")
    cr = {r["claimId"]: r for r in ca["claimResults"]}
    serial = json.dumps(cl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ca["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ca["gate"] == "pass" and ca["toolFiles"] == report["toolFiles"]
          and ca["summary"]["error"] == ca["summary"]["warning"] == 0
          and len(cr) == len(cl["claims"]) == len(ca["claimResults"]) == 13
          and cl["completion"]["asserted"] is False
          and {row["id"]: row["state"] for row in cl["claims"]}
          == {k: v["declaredState"] for k, v in cr.items()}
          and cr["datum"]["originFamilyCount"] == 1 and cr["search"]["silenceStrength"] == "weak"
          and cr["shallow"]["declaredState"] == crossing["route_depth"] == "unknown"
          and cr["identity"]["declaredState"] == crossing["event_source"] == "not-supported",
          "Cádiz interior crossing exceeds scoped evidence")
    central = cc["summary"]["20"]
    check(cc["designSha256"] == hashlib.sha256((phase / "cadiz-design.json").read_bytes()).hexdigest()
          and cc["inputSha256"] == hashlib.sha256((phase / "cadiz-inputs.json").read_bytes()).hexdigest()
          and cc["primaryRadiusM"] == crossing["primary_radius_m"] == 20
          and len(cc["limits"]["rows"]) == crossing["cad_soundings"] == 19
          and cc["limits"]["rows"][14] == [615, "hard", 40, -30, *crossing["cad615_rock_cm_AB"]]
          and crossing["cad615_rock_cm_AB"] == [50, -20]
          and cc["limits"]["continuousBarrier"] is cc["limits"]["contemporaryBottom"] is None
          and central["all"]["n"] == crossing["surface_checks"] == 10
          and central["all"]["maeCm"] == crossing["terrain_mae_cm_AB"] == [141, 41]
          and [central["postHocLeaveOneOut"][k]["heldOutMaeCm"] for k in ("A", "B")]
          == crossing["posthoc_offset_mae_cm_AB"] == [71, 56]
          and all(v["all"]["closerABtie"] == [1, 9, 0] for v in cc["summary"].values()),
          "check surface proxy comparisons and contact depths")
    gades = data("current-finding")["gades_harbour"]
    gd, gl, ga = data("gades-check"), data("gades-ledger"), data("gades-audit")
    gr = {row["claimId"]: row for row in ga["claimResults"]}
    serial = json.dumps(gl, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(ga["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and ga["gate"] == "pass" and ga["toolFiles"] == report["toolFiles"]
          and ga["summary"]["error"] == ga["summary"]["warning"] == 0
          and len(gr) == len(gl["claims"]) == len(ga["claimResults"]) == 15
          and gl["completion"]["asserted"] is False
          and {row["id"]: row["state"] for row in gl["claims"]}
          == {k: v["declaredState"] for k, v in gr.items()},
          "Cádiz claims diverge from their strict audit")
    check(gd["inputSha256"] == hashlib.sha256((phase / "gades-inputs.json").read_bytes()).hexdigest()
          and gd["catalogue"]["matched"] == gades["catalogue_overlap"] == 24
          and len(gd["catalogue"]["inventory"]) == 61
          and gd["catalogue"]["boneDepthHits"] == [] and gd["catalogue"]["assayToInventoryId"] is None
          and gr["inventory"]["originFamilyCount"] == 1
          and gr["bone-link"]["silenceStrength"] == gades["dated_bone_lookup"] == "weak"
          and gr["passage"]["silenceStrength"] == gades["exclude_remote_sill"] == "not-testable"
          and gr["passage"]["declaredState"] == gd["throughPassage"] == gades["through_passage"] == "unknown"
          and not any(gr[k]["silenceDiagnostics"]["contrast"]["discriminates"] for k in ("passage", "bone-link")),
          "catalogue or channel coverage overpromoted")
    cal = {row["reference"]: row["curves"]["IntCal20"] for row in gd["calibrations"]["assays"]}
    check(gd["vertical"]["seedBelowCCm"] == gades["seed_below_c_cm"] == 28
          and gd["vertical"]["core3FDate"] is gades["core3_f_date"] is None
          and gd["vertical"]["correlatedBeds"] is None
          and gd["rates"]["printedRounded"] == [65, 10, 79, 12]
          and gd["rates"]["changedEndMmPerYear"] == 45.4438
          and gd["rates"]["omitFigurineGrapeToSeed"] == 23.8832
          and len(cal) == 9 and 0.08 < cal["Beta-630842"]["printedWindowMass"] < 0.14
          and gr["early-c"]["declaredState"] == gades["pre_plato_c_if_intact"] == "contradicted"
          and gr["event"]["declaredState"] == gd["eventAttribution"] == gades["common_event"] == "unknown"
          and gr["identity"]["declaredState"] == gd["identity"] == gades["identity"] == "not-supported",
          "Cádiz constraints changed: review sample order, rate sensitivity, calibration or identity")
    sicily = data("current-finding")["sicily_control"]
    source, gate = data("sicily-ledger"), data("sicily-audit")
    by_id = {row["claimId"]: row for row in gate["claimResults"]}
    serial = json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(gate["inputSha256"] == hashlib.sha256(serial.encode()).hexdigest()
          and gate["gate"] == "pass" and gate["toolSha256"] == report["toolSha256"]
          and gate["summary"]["error"] == gate["summary"]["warning"] == 0
          and len(by_id) == len(source["claims"]) == len(gate["claimResults"]) == 16
          and source["completion"]["asserted"] is False
          and by_id["speaker"]["declaredState"] == sicily["hermocrates_as_teller"] == "contradicted"
          and by_id["tyndaris"]["declaredState"] == sicily["tyndaris_pre_dialogue_date"] == "unknown"
          and by_id["west-search"]["silenceStrength"] == sicily["western_fragment_silence"] == "weak"
          and by_id["origin"]["declaredState"] == sicily["identified_polity"] == "not-supported",
          "Athenian comparative claims exceed evidence or diverge from ledger")
    words, extra, narrow, facts = (data(k) for k in ("athens-hits", "sicily-expanded", "sicily-hits", "sicily-check"))
    for key, sha in [("athens-screen", words["configSha256"]), ("sicily-screen", narrow["parametersSha256"]),
                     ("sicily-sensitivity", extra["settings"]), ("sicily-expanded", words["rosterReportSha256"]),
                     ("sicily-hits", extra["baseResultSha256"]), ("sicily-inputs", facts["inputSha256"])]:
        check(sha == hashlib.sha256((phase / f"{key}.json").read_bytes()).hexdigest(), f"{key}: changed inputs")
    check(words["files"] == sicily["greek_files"] == sum(x["files"] for x in extra["panels"].values()) == 255
          and words["words"] == sicily["word_tokens"] == sum(x["words"] for x in extra["panels"].values()) == 2629309
          and [(x[4], x[5], x[3] - x[2] + 1) for x in words["full"]]
          == [("243a", "243c", 87), ("243b", "243c", 21), ("25b", "25b", 43)]
          and sicily["distinct_full_pattern_works"] == ["Menexenus 243b–c", "Timaeus 25b"]
          and sicily["pattern_independent_witnesses"] is False
          and facts["hermocratesTurns"] == {"031": 1, "032": 1}
          and (facts["fragments"]["textRows"], facts["fragments"]["numbers"]) == (71, 64),
          "Sicilian controls: overlapping passage or author double count")
    folder = root / "spatial/phase2/kane-control"
    original = json.loads((phase / "kane-control.geojson").read_text())["features"]
    mapped = json.loads((folder / "map-handoff.geojson").read_text())["features"]
    meta = json.loads((folder / "map-handoff.manifest.json").read_text())["features"]
    check(len(meta) == len(mapped) == len(original) == 1 and mapped == original
          and meta[0]["geometry"] == original[0]["geometry"] == {"type": "Point", "coordinates": [26.818592, 39.034944]}
          and all(meta[0][key] == mapped[0]["properties"][key] for key in
                  ("sensitivity", "featureRole", "fieldwork_authorized", "precision", "googleMapsLink", "sourceCredit"))
          and meta[0]["featureRole"] == "control" and meta[0]["sensitivity"] == "public"
          and meta[0]["fieldwork_authorized"] is False
          and "26.81859200,39.03494400,0" in (folder / "map-handoff.kml").read_text()
          and facts["core"] == {"sampleCmBelowBoundary": [10, 15, 21, 40, 88],
                                "datedFillContacts": 0, "battleOrClosureYear": None},
          "Kane: reference core changed or a date assigned to an undated boundary")
    tyre = data("current-finding")["tyre_control"]
    readings, log, audit = data("tyre-check"), data("tyre-ledger"), data("tyre-audit")
    statuses = {c["claimId"]: c for c in audit["claimResults"]}
    canonical = json.dumps(log, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(audit["inputSha256"] == hashlib.sha256(canonical.encode()).hexdigest()
          and audit["toolSha256"] == report["toolSha256"] and audit["gate"] == "pass"
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and log["completion"]["asserted"] is False
          and len(statuses) == len(audit["claimResults"]) == len(log["claims"]) == 16,
          "Tyre ledger, audit or completion drift")
    check(readings["inputSha256"] == hashlib.sha256((phase / "tyre-inputs.json").read_bytes()).hexdigest()
          and len(readings["hebrew"]["spellingOrLemma"]) == 14
          and readings["hebrew"]["sameClosingWords"] == ["Ezek.27.36", "Ezek.28.19"]
          and readings["physical"]["commonEnvelopeCalBCE"] == [740, 410]
          and readings["physical"]["cityLossDate"] is None
          and readings["physical"]["coevalDepositionEstablished"] is False,
          "Tyre comparison or sample-to-event transfer")
    check((tyre["third_campaign"], tyre["eighth_campaign"]) == ("Tyre", "Ša-pī-Bēl")
          and statuses["island-return"]["declaredState"] == tyre["permanent_sixth_century_loss"]
          == statuses["target-switch"]["declaredState"] == statuses["campaign-swap"]["declaredState"] == "contradicted"
          and statuses["event-check"]["silenceStrength"] == tyre["dated_bed_non_observation"] == "weak"
          and statuses["marine-cause"]["declaredState"] == tyre["earthquake_cause"] == "unknown"
          and statuses["story-route"]["declaredState"] == tyre["specific_transmission"]
          == statuses["identity"]["declaredState"] == tyre["identity"] == "not-supported",
          "Tyre event, source transfer or identity overclaim")
    route = data("current-finding")["witness_route"]
    witnesses, witness_gate = data("witness-ledger"), data("witness-audit")
    raw_witness = json.dumps(witnesses, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    wc = {c["claimId"]: c for c in witness_gate["claimResults"]}
    check(witness_gate["inputSha256"] == hashlib.sha256(raw_witness.encode()).hexdigest()
          and witness_gate["toolSha256"] == report["toolSha256"] and witness_gate["gate"] == "pass"
          and witness_gate["summary"]["error"] == witness_gate["summary"]["warning"] == 0
          and len(wc) == len(witness_gate["claimResults"]) == len(witnesses["claims"]) == 13
          and {c["id"] for c in witnesses["claims"]} == wc.keys()
          and all(wc[c["id"]]["declaredState"] == c["state"] for c in witnesses["claims"])
          and witnesses["completion"]["asserted"] is False, "witness audit or ledger drift")
    obj = data("witness-check")
    catalogue = obj["catalogue"]
    check(catalogue["field"] == route["field"] == "P/04/II/121/2003"
          and catalogue["inventory"] == route["museum"] == "A/DJ 8108/1"
          and catalogue["fieldMatrix"] is catalogue["directMarineAssociation"] is route["original_field_inventory"] is None
          and wc["cig-link"]["declaredState"] == route["published_identity"] == "supported"
          and wc["palacio-horizon"]["declaredState"] == route["sealed_context"] == "unknown"
          and wc["source-discrimination"]["declaredState"] == "not-supported"
          and wc["island-search"]["silenceStrength"] == "weak" and route["western_loss_identified"] is False,
          "published sherd crosswalk promoted or retelling missed")
    nav, phrase = data("shoals-hits"), data("disappearance-hits")
    for path, digest in [("port-inputs", obj["portInputsSha256"]), ("witness-inputs", obj["inputSha256"]),
                         ("shoals-screen", nav["screenSha256"]), ("disappearance-screen", phrase["screenSha256"]),
                         ("shoals-hits", phrase["navigationSha256"])]:
        check(digest == hashlib.sha256((phase / f"{path}.json").read_bytes()).hexdigest(), f"{path}: input drift")
    check(nav["inventorySha256"] == phrase["inventorySha256"] == data("western-name-audit")["nameScan"]["inventorySha256"]
          and nav["works"] == phrase["works"] == 62 and nav["tokens"] == phrase["tokens"] == 891370
          and nav["counts"]["all"] == [0, 1, 1] and phrase["counts"]["sea+vanish+island"] == [1, 1, 1, 2, 2]
          and [row[2] for row in phrase["phraseOnlyReview"]] == ["7.6.3", "7.235.2"]
          and phrase["controls"]["critias"] == [] and bool(phrase["controls"]["timaeus"]),
          "Greek comparator universe or phrase control drift")
    estuary = data("current-finding")["estuary_checks"]
    regional = estuary["regional"]
    port = regional["huelva"]["follow_up"]
    advance = regional["huelva"]["port_test"]
    sample, section, port_gate = data("port-check"), data("port-ledger"), data("port-audit")
    port_body = json.dumps(section, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(port_gate["inputSha256"] == hashlib.sha256(port_body.encode()).hexdigest()
          and port_gate["gate"] == "pass" and port_gate["toolSha256"] == report["toolSha256"]
          and port_gate["summary"]["error"] == port_gate["summary"]["warning"] == 0
          and section["completion"]["asserted"] is False, "port ledger or gate drift")
    verdicts = {v["claimId"]: v for v in port_gate["claimResults"]}
    check(len(section["claims"]) == len(verdicts) == len(port_gate["claimResults"]) == 13
          and {v["id"] for v in section["claims"]} == verdicts.keys()
          and all(verdicts[v["id"]]["declaredState"] == v["state"] for v in section["claims"])
          and verdicts["file-search"]["silenceStrength"] == verdicts["assay-search"]["silenceStrength"] == "weak"
          and verdicts["foram-match"]["originFamilyCount"] == 1
          and verdicts["joint-loss"]["declaredState"] == advance["same_urban_event"] == "not-supported"
          and verdicts["palacio-carrier"]["declaredState"] == advance["witness_delivery"] == "not-supported",
          "port lineage, retrieval, chronology or transmission drift")
    profile, urban = sample["foraminifera"], sample["urban"]
    check(profile["prefixesUsingSums"]["equal"] == profile["prefixesUsingSums"]["compared"] == 28
          and profile["prefixesUsingPrintedTotals"]["equal"] == 23
          and profile["printedTotals"][3] == 12 and profile["recomputedTotals"][3] == 11
          and urban["physicalInventoryJoin"] is urban["bedToWallJoin"] is advance["inventory_crosswalk"] is None
          and urban["figure10"]["330"] == ["I", 22] and urban["figure10"]["308"] == ["II", 21]
          and urban["palacioFieldLabel"] == advance["palacio_illustration"] == "P/04/II/121/2003"
          and sample["dates"]["pairedRangesOverlappingBroad"] == 0 and len(sample["dates"]["rows"]) == 10,
          "numerical reuse or urban section drift")
    for path in (phase / "port-inputs.json", phase / "huelva-inputs.json", root / "scripts/donana_calibration.py"):
        check(sample["inputs"][path.name] == hashlib.sha256(path.read_bytes()).hexdigest(),
              f"port input drift: {path.name}")
    huelva, reviewed = data("huelva-ledger"), data("huelva-audit")
    raw = json.dumps(huelva, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(reviewed["inputSha256"] == hashlib.sha256(raw.encode()).hexdigest()
          and reviewed["gate"] == "pass" and reviewed["toolSha256"] == report["toolSha256"]
          and "epistemic_lineage.py" in reviewed["toolFiles"] and reviewed["toolFiles"] == report["toolFiles"]
          and reviewed["summary"]["error"] == reviewed["summary"]["warning"] == 0
          and huelva["completion"]["asserted"] is False, "Huelva ledger or lineage gate drift")
    hr = {item["claimId"]: item for item in reviewed["claimResults"]}
    check(len(hr) == len(huelva["claims"]) == len(reviewed["claimResults"]) == 12
          and {item["id"] for item in huelva["claims"]} == hr.keys()
          and all(hr[item["id"]]["declaredState"] == item["state"] for item in huelva["claims"])
          and hr["silent-bowl"]["silenceStrength"] == "weak"
          and hr["silent-bowl"]["silenceDiagnostics"]["contrast"]["discriminates"] is False
          and hr["published-contact"]["silenceStrength"] == "moderate"
          and hr["vr3-assay"]["declaredState"] == port["vr3_lab_identity"] == "unknown"
          and hr["vr3-wall"]["declaredState"] == port["vr3_wall"] == "not-supported"
          and hr["content-carrier"]["declaredState"] == port["carrier"] == "not-supported"
          and hr["uniform-offset"]["declaredState"] == "contradicted"
          and all(hr[k]["directKeyedFamilyCount"] == hr[k]["originFamilyCount"] == 1
                  for k in ("fig12-duplicate", "phase-sequence", "vr3-reuse", "route")),
          "Huelva silence, independence, synchrony or transmission drift")
    cross = data("huelva-check")
    check(cross["inputSha256"] == hashlib.sha256((phase / "huelva-inputs.json").read_bytes()).hexdigest()
          and cross["fig12"]["distinctObjects"] == port["fig12_objects"] == 1
          and cross["fig12"]["catalogueEntries"] == 2 and cross["fig12"]["sealedContact"] is None
          and port["wall_contact"] == "unknown" and cross["sameAssay"] is cross["sameUrbanEvent"] is None
          and len(cross["greekSectionSha256"]) == 13
          and cross["vr3TwoSigmaOnly"]["geom"]["overlapsWindow"] is True
          and cross["vr3TwoSigmaOnly"]["basal"]["overlapsWindow"] is False,
          "Huelva crosswalk, dating limits or Greek evidence changed")
    links = data("estuary-links-ledger")
    link_report = data("estuary-links-audit")
    body = json.dumps(links, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(link_report["inputSha256"] == hashlib.sha256(body.encode()).hexdigest()
          and link_report["gate"] == "pass" and link_report["toolSha256"] == report["toolSha256"]
          and link_report["summary"]["error"] == link_report["summary"]["warning"] == 0
          and links["completion"]["asserted"] is False, "estuary links audit drift")
    claim_map = {r["claimId"]: r for r in link_report["claimResults"]}
    check(len(claim_map) == len(link_report["claimResults"]) == len(links["claims"]) == 11
          and len({c["id"] for c in links["claims"]}) == 11
          and all(claim_map[c["id"]]["declaredState"] == c["state"] for c in links["claims"])
          and claim_map["thesis-retrieval"]["silenceStrength"] == "weak"
          and claim_map["huelva-tsunami"]["declaredState"] == regional["huelva"]["tsunami"] == "unknown"
          and claim_map["huelva-transmission"]["declaredState"] == regional["huelva"]["transmission"] == "not-supported"
          and regional["huelva"]["event_century_bce"] is None, "unresolved transfer or chronology promoted")
    ctx = data("estuary-context")
    faunal = ctx["lebrija"]["fauna"]
    le = regional["lebrija_IV"]
    check(ctx["sourceRegisterSha256"] == hashlib.sha256((phase / "estuary-source-checks.json").read_bytes()).hexdigest()
          and ctx["survey"]["sameNameDifferentEntries"] == [regional["other_record_same_name"], regional["survey_alias"]]
          == [29, 86] and ctx["survey"]["tiesToMT2"] is None
          and faunal["IV"]["totalRemainsNRT"] == le["remains"] == 41 and faunal["IV"]["volumeM3"] == le["volume_m3"] == 1.88
          and le["wave_ended_occupation"] == claim_map["lebrija-cause"]["declaredState"] == "not-supported"
          and claim_map["lebrija-empty"]["declaredState"] == "contradicted", "survey key or occupation limits drift")
    samples = data("pradillo-check")
    counts = samples["totals"]
    check(samples["transcriptionSha256"] == hashlib.sha256((phase / "pradillo-inputs.json").read_bytes()).hexdigest()
          and [counts[k] for k in ("labRows", "numeric", "adjacentDated", "medianReversals")]
          == [regional["pradillo"][k] for k in ("lab_rows", "ages", "adjacent", "reversals")] == [46, 45, 41, 22]
          and sum(samples["proseChecks"]["allPrintedRangesIncluding1150BCE"].values(), [])
          == regional["pradillo"]["raw_overlap_1150_BCE"] == ["KIA-56959"]
          and claim_map["pradillo-join"]["declaredState"] == "not-supported", "Pradillo scope or counterexample drift")
    comparison = data("car21-dates")
    check(comparison["samples"]["CAR21"]["lab_id"] == regional["car21"]["measurement"] == "Beta-412221"
          and regional["car21"]["measurement_count"] == 1 and regional["car21"]["direct_site_date"] is False
          and regional["car21"]["original_run_verified"] is False, "CAR21 sample identity or calibration overreach")
    chart = json.loads((root / "plates/estuary-chronology.manifest.json").read_text())
    for path, digest in {**chart["inputs"], chart["artifact"]: chart["sha256"], chart["render"]: chart["renderSha256"]}.items():
        check(hashlib.sha256((root / path).read_bytes()).hexdigest() == digest, f"age chart drift: {path}")
    public = root / "spatial/phase2/estuary-controls"
    gis = json.loads((public / "map-handoff.geojson").read_text())["features"]
    cells = json.loads((phase / "estuary-controls.geojson").read_text())["features"]
    summary = json.loads((public / "map-handoff.manifest.json").read_text())["features"]
    check(len(gis) == len(summary) == len(cells) == 7, "unexpected published controls")
    for point, geo, row in zip(cells, gis, summary, strict=True):
        check(point["id"] == geo["id"] == row["featureId"] and point["geometry"] == geo["geometry"] == row["geometry"]
              and geo["properties"]["googleMapsLink"] == row["googleMapsLink"]
              and row["featureRole"] == "control" and row["sensitivity"] == "public"
              and geo["properties"]["fieldwork_authorized"] is row["fieldwork_authorized"] is False,
              "public control point or map metadata drift")
    supplemental, audit = data("estuary-ledger"), data("estuary-audit")
    canonical = json.dumps(supplemental, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    check(audit["inputSha256"] == hashlib.sha256(canonical.encode()).hexdigest()
          and audit["toolSha256"] == report["toolSha256"]
          and "epistemic_replay.py" in audit["toolFiles"] and audit["toolFiles"] == report["toolFiles"]
          and audit["gate"] == "pass" and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and supplemental["completion"]["asserted"] is False, "estuary audit binding or status drift")
    supplement = {row["claimId"]: row for row in audit["claimResults"]}
    check(len(supplement) == len(supplemental["claims"]) == len(audit["claimResults"]) == 6
          and all(supplement[c["id"]]["declaredState"] == c["state"] for c in supplemental["claims"])
          and supplement["mt2-table"]["silenceStrength"] == "moderate"
          and supplement["rajaldabas-wave"]["declaredState"] == estuary["rajaldabas"]["wave_ended_occupation"]
          == "not-supported", "MT2 non-observation or causal assessment drift")
    terrain, hydro = data("cardales-matched"), data("cardales-flood")
    check(terrain["protocolSha256"] == hydro["protocol"]["sha256"]
          == hashlib.sha256((phase / "cardales-controls-protocol.json").read_bytes()).hexdigest()
          and hydro["sourceManifest"]["sha256"] == hashlib.sha256((phase / "cardales-inputs.json").read_bytes()).hexdigest(),
          "control comparison protocol or input drift")
    primary = terrain["sensitivity"]["4"]["primary"]
    rows = primary["marshRows"]
    match = estuary["cardales_matched"]
    check(len(rows) == match["other_highs"] == 39
          and sum(r[2] > 0 for r in rows) == match["pass"] == 19
          and sum(r[2] >= 10 for r in rows) == match["at_least_B"] == 10
          and sum(r[1] for r in rows) == 31 and match["construction_and_date"] == "unknown",
          "matched comparison denominator or interpretation changed")
    flooded = hydro["series"]["v2"]["byShift"]["center"]
    check(flooded["signCounts"] == {"positive": 7, "tie": 4, "negative": 0}
          and hydro["pairSummary"]["center"]["sameSign"] == 9 and flooded["median"] == 40
          and estuary["flood_v2"] == {"drier_inside": 7, "ties": 4, "wetter_inside": 0, "independent_of_terrain": False},
          "hydroperiod signs or product dependency drift")
    dates_c = data("rajaldabas-chronology")
    check(dates_c["mt2"]["inTable2"] is estuary["rajaldabas"]["MT2_in_2015_table_2"] is False
          and dates_c["allFour"]["marginalOverlap"]["calBP"] == [3203, 3073]
          and dates_c["s7DepthComparison"]["depthConflict"] is True
          and estuary["rajaldabas"]["direct_contact"] == "unknown"
          and estuary["rajaldabas"]["same_horizon_as_event_A"] is False, "younger event or direct date drift")
    graph = data("candidate-graph")
    nodes = {node["id"] for node in graph["nodes"]}
    check(len(nodes) == len(graph["nodes"]) and all({edge["from"], edge["to"]} <= nodes for edge in graph["edges"]),
          "duplicate graph node or missing endpoint")
    for field, summary_field in (("notes", "note"), ("errors", "error"), ("warnings", "warning")):
        check(findings[field] == report["summary"][summary_field], "outdated audit counts")
    claims = {c["id"]: c for c in ledger["claims"]}
    results = {r["claimId"]: r for r in report["claimResults"]}
    check(len(results) == len(claims) == len(report["claimResults"]) == len(ledger["claims"])
          and results.keys() == claims.keys(), "ledger and report membership differ")
    for key, claim in claims.items():
        check(claim["state"] == results[key]["declaredState"], f"{key} state drift")
        if "silence" in claim:
            declared = claim["silence"]["contrast"]["traceMoreLikelyUnder"]
            outcome = results[key]["silenceDiagnostics"]["contrast"]["discriminates"]
            check(outcome is (declared == "target"), f"{key} rival comparison drift")
    check(results["claim-cabannas-radar"]["silenceStrength"] == "weak"
          and results["claim-cabannas-deep-absence"]["silenceStrength"] == "not-testable"
          and claims["claim-cabannas-deep-absence"]["state"] == "not-supported",
          "a shallow radar report cannot test a deep absence")
    check(results["claim-s6-depth-conflict"]["originFamilyCount"] == 1
          and claims["claim-s6-cv1-context"]["state"] == "unknown",
          "shared assay was promoted to independent or contextual evidence")
    relief = data("hinojos-relief")
    protocol = phase / "hinojos-relief-protocol.json"
    check(relief["protocolSha256"] == hashlib.sha256(protocol.read_bytes()).hexdigest(),
          "terrain protocol differs from the pre-elevation design")
    check(relief["quality"]["independentAcquisitionCount"] == 1
          and results["claim-hinojos-fixed-relief"]["declaredState"] == "supported"
          and data("current-finding")["hinojos_lineage_result"]["later_locator_review"]["construction_and_date"] == "unknown",
          "a repeated surface patch or duplicate elevation service was promoted")
    profiles = data("hinojos-profile-lengths")["methodTotals"]["electricalTomography"]
    check(profiles["listedProfileSumM"] == 252 and profiles["publishedTotalM"] == 414
          and data("hinojos-survey-crosswalk")["cartography"]["originalToProjectLabel"] is None,
          "unreconciled electrical lines or assumed map identity")
    plate = json.loads((root / "plates/hinojos-locators.manifest.json").read_text())
    for key, path in (("plateSha256", root / "plates/hinojos-locators.jpg"),
                      ("scriptSha256", root / "scripts/render_hinojos_locators.py"),
                      ("annotationSourceSha256", phase / "hinojos-aerial-comparison.json")):
        check(plate[key] == hashlib.sha256(path.read_bytes()).hexdigest(), f"plate binding drift: {key}")
    check(plate["plateExtentEPSG25830"] == [198325, 4095225, 198875, 4095775], "inconsistent plate extent")
    handoff = root / "spatial/phase2/hinojos-relief"
    features = json.loads((handoff / "map-handoff.geojson").read_text())["features"]
    summaries = json.loads((handoff / "map-handoff.manifest.json").read_text())["features"]
    check(len(features) == len(summaries) == 11, "claim and coverage feature inventory drift")
    for f, m in zip(features, summaries, strict=True):
        check(f["id"] == m["featureId"] and f["geometry"] == m["geometry"]
              and f["properties"]["googleMapsLink"] == m["googleMapsLink"]
              and f["properties"]["sensitivity"] == m["sensitivity"] == "public"
              and m["fieldwork_authorized"] is False, "locator summary mismatch")

    archive = data("hinojos-csic-records")
    certs = data("hinojos-certificate-comparison")
    shell = certs["assays"]["287646"]
    check(len(certs["assays"]) == 16 and shell["core"] == "S6" and shell["depthCm"] == [500, 500]
          and shell["measuredBP"] == [3990, 40] and shell["conventionalBP"] == [4370, 40]
          and certs["s6DepthDifferenceCm"] == 450 and certs["s6LabBoxIfLiteral"] == 2
          and certs["s6PaperBoxIfSameCore"] == 1, "original assay or core-box conflict drift")
    check(certs["s11WithinBinDifference14CYr"] == 1670 and certs["s1BetaPredatesReportedDrilling"] is True
          and archive["s1"]["independent2016Assays"] is False, "S1 or S11 conflicts lost")
    check(archive["geophysics"]["deepAbsenceSupported"] is False
          and archive["confirmedSettlement"] is False and archive["fieldworkAuthorized"] is False,
          "unsupported archaeological promotion")
    check(archive["pottery"]["matchedToBeta287646"] is False and archive["pottery"]["inventoryCount"] is None
          and archive["s6"]["datesPottery"] is False, "group photo was treated as a dated inventory")
    lineage = data("hinojos-source-lineage-audit")
    photo = lineage["catalogue_gap"]["carrizosa_group_photo"]
    check(photo["published"] is True and photo["item_level_key_found"] is False
          and photo["assay_link_found"] is False, "photo and inventory were conflated")
    geo = json.loads((root / "spatial/phase2/frontier-aoi-controls.geojson").read_text())
    props, = [f["properties"] for f in geo["features"] if f["id"] == "el-abalario-carrizosa-search-zone"]
    graph = data("el-abalario-event-a-search-plan")["graphs"]["measurement_graph"]
    records = [lineage["identifier_reconciliation"]["sample_alias"], props["shared_assay"],
               graph["shared_assay"], data("el-abalario-occupied-context-audit")["shared_assay"]]
    check(props["sample_alias"] is None and graph["confirmed_alias"] is None
          and records[0]["depth_m"] is None, "physical sample alias reintroduced")
    for item in records:
        check(item["sample_id"] == archive["s6"]["id"] == "B-287646"
              and item["laboratory_submission_depth_cm"] == archive["s6"]["labDepthCm"] == 500
              and item["published_2014_depth_cm"] == item["published_2015_depth_cm"]
              == archive["s6"]["publishedDepthCm"] == 50 and item["resolved_depth_cm"] is None
              and item["physical_context_equivalence"] is False, "map or case resolved a disputed depth")

    dates = data("event-a-dates")
    comparison = data("valencina-donana-synchronization-test")["same_program_multicore_correlation"]["shell_age_comparison"]
    check(dates["publishedIntersectionCalBP"] == comparison["five_printed_envelope_intersection_cal_bp"]
          == [4066, 3931] and dates["windowCalBP"] == [4249, 4149]
          and dates["separationFromValencinaWindowYears"] == comparison["separation_from_valencina_window_years"] == 83
          and dates["allFive"]["T"] == 46.923913 and dates["allFive"]["df"] == 4
          and comparison["pooled_event_age_supported"] is False, "shell fit or depositional limit drift")
    pn = data("donana-calibration-sensitivity")
    check(pn["case"]["measurement_origin_count"] == 1 and len(pn["publication_records"]) == 3
          and all(p["reported_envelope_overlap_cal_bp"] == [dates["windowCalBP"]]
                  for p in pn["publication_records"]), "one-shell overlap drift")

    western = data("western-name-audit")
    doc = western["papyrusAudit"]["documents"][0]
    check(doc["dclp"] == "59974" and doc["copyCE"] == [100, 199] and doc["bodyNameHits"] == []
          and doc["column2SuppliedLineLabels"] == ["0", "18", "19"], "copy, body or restoration drift")
    matrix = data("pre-platonic-transmission-matrix")["witnesses"]
    fragment, = [w for w in matrix if w["id"] == "hellanicus-atlantis-poxy-1084"]
    pilot = data("formal-textual-discriminator")["western_source_family"]
    check(fragment["transmission_status"] == "attribution_only"
          and fragment["id"] in pilot["attribution_only_exclusions"]
          and fragment["id"] not in pilot["secure_witness_ids"]
          and len(set(pilot["secure_witness_ids"])) == 9, "indirect attribution counted as a secure witness")
    key = "claim-gadeira-eumelos"
    denominator = claims[key]["silence"]["denominator"]
    baseline = phase / "preplatonic-greek-concordance.json"
    corpus = data("preplatonic-greek-concordance")["corpus"]
    scan = western["nameScan"]
    check(denominator["frozenArtifact"] == baseline.relative_to(root).as_posix()
          and denominator["frozenSha256"] == hashlib.sha256(baseline.read_bytes()).hexdigest()
          and denominator["searched"] == denominator["total"] == scan["workCount"] == corpus["work_count"] == 62
          and corpus["commit"] == scan["commit"] and corpus["word_count"] == scan["tokenCount"] == 891370,
          "name-search denominator or source drift")
    counts = Counter(hit[1] for hits in scan["hits"].values() for hit in hits)
    gadeira = {k for k, hits in scan["hits"].items() if any(h[1] == "gadeira" for h in hits)}
    check(counts == scan["totals"] == {"atlas": 21, "eumelos": 12, "gadeira": 2}
          and len(gadeira) == 2 and gadeira == set(scan["worksContainingGadeira"])
          and all(h[1] != "eumelos" for k in gadeira for h in scan["hits"][k])
          and scan["positiveControl"]["threeWaySpan"] == 31
          and results[key]["silenceStrength"] == "moderate", "pattern counts or bounded conclusion drift")
    return issues
