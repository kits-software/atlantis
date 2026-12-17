"""Prevent modern water, model scenarios or weak silence from dating the inlet."""
from hashlib import sha256
import json


def validate_water(phase, data, check, report):
    def checksum(name):
        return sha256((phase/f"water-{name}.json").read_bytes()).hexdigest()

    result = data("current-finding")["repertoire"]
    ledger, audit = data("repertoire-ledger"), data("repertoire-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    readings, draw = data("repertoire-check"), data("discovery-004-draw")
    pool = data("discovery-004-pool")["pool"]
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 11 and ledger["completion"]["asserted"] is False
          and tests["pair"]["originFamilyCount"] == 1 and tests["reuse"]["originFamilyCount"] == 2
          and tests["borrow"]["declaredState"] == readings["directBorrowing"] == result["directBorrowing"] == "unknown"
          and tests["identity"]["declaredState"] == readings["identity"] == result["identity"] == "not-supported"
          and all(tests[k.lower()]["declaredState"] == readings["harbourClosure"][k] == "unknown"
                  for k in ("Huelva", "Pyrgi"))
          and readings["exploratory"] is True and len(readings["readings"]) == 8
          and draw == readings["draw"] and len(pool) == 8 and int(draw["seed"], 16) % 8 == draw["index"] == 0
          and pool[0] == draw["selected"] == "Etruria: Pyrgi"
          and draw["sha256"] == sha256((phase/"discovery-004-pool.json").read_bytes()).hexdigest(),
          "Repertoire: shared praise, later land use and a raid cannot identify a lost port")

    result = data("current-finding")["tagus"]
    ledger, audit = data("tagus-ledger"), data("tagus-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    tagus, scale = data("tagus-check"), data("tagus-sensitivity-audit")
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 11 and ledger["completion"]["asserted"] is False
          and tests["channel"]["declaredState"] == tagus["historicalIsland"] == result["historicalIsland"] == "unknown"
          and tests["identity"]["declaredState"] == tagus["identity"] == result["identity"] == "not-supported"
          and tests["sevdatum"]["originFamilyCount"] == 1
          and tagus["designSha256"] == sha256((phase/"tagus-design.json").read_bytes()).hexdigest()
          and data("tagus-bounds")["inputSha256"] == sha256((phase/"tagus-check.json").read_bytes()).hexdigest()
          and scale["resultSha256"] == sha256((phase/"tagus-bounds.json").read_bytes()).hexdigest()
          and scale["designSha256"] == sha256((phase/"tagus-sensitivity.json").read_bytes()).hexdigest()
          and scale["gate"] == "pass" and scale["classification"] == "model-sensitive"
          and len(tagus["terrain"]) == 104 and len(tagus["observed"]) == 18,
          "Tagus: modern enclosure is not ancient island identification")

    result = data("current-finding")["olaia"]
    ledger, audit = data("olaia-ledger"), data("olaia-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 20 and ledger["completion"]["asserted"] is False
          and tests["tide"]["declaredState"] == "unknown"
          and tests["grid"]["originFamilyCount"] == tests["drawing"]["originFamilyCount"] == 1
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["quiet"]["silenceStrength"] == "weak"
          and tests["earlier"]["originFamilyCount"] == tests["younger"]["originFamilyCount"] == 1
          and tests["order"]["originFamilyCount"] == 2
          and tests["rock"]["declaredState"] == tests["origins"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Santa Olaia: the registered crossing does not date a marine passage")
    gap = data("olaia-check")
    check(all(gap[k+"Sha256"]==sha256((phase/f).read_bytes()).hexdigest()
              for k,f in (("input","olaia-inputs.json"),("places","olaia-places.geojson"),("prior","portugal-check.json")))
          and gap["links"]["stressPositions"]==405 and gap["inventory"]["youngerLabJoin"] is None
          and len(gap["inventory"]["youngerCandidates"])==7
          and gap["ironAgePassage"]==result["ironAgePassage"]=="unknown"
          and gap["independentTransmission"]==result["independentTransmission"]=="not-established",
          "Separate boreholes, molars, older design lines and terminal chronology")

    profile, scale = data("olaia-profile"), data("olaia-scale-audit")
    grid = profile["grid"]
    check(profile["inventoryInputSha256"] == gap["inputSha256"]
          and scale["designSha256"] == sha256((phase/"olaia-scale.json").read_bytes()).hexdigest()
          and scale["resultSha256"] == sha256((phase/"olaia-profile.json").read_bytes()).hexdigest()
          and scale["gate"] == "pass" and scale["classification"] == "model-sensitive"
          and all("06-edge" in fits and "01-02" not in fits for fits in profile["compatible"].values())
          and profile["depth"]["directNorthernBeachDate"] == result["northBeachDate"] == "unknown"
          and profile["depth"]["inBand06"] == [] and len(profile["assays"][1]) == 13
          and (grid["drawings"],grid["gridKeys"]) == (47,12)
          and grid["assayToSquare"] is grid["profileToCore"] is None
          and grid["allPossibleTeeth"] == gap["inventory"]["youngerCandidates"]
          and grid["teethInProfileSquare"] == [[156,"F1862"]],
          "North slope: a plotted edge, laboratory age and square number do not establish one dated beach")

    result = data("current-finding")["portugal"]
    ledger, audit = data("portugal-ledger"), data("portugal-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 22 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["quiet"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("burial","actions","ban"))
          and tests["closure"]["declaredState"] == tests["island"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Portugal: neither shoaling nor a trading restriction proves a lost island")
    pt = data("portugal-check")
    check(all(pt[k+"Sha256"]==sha256((phase/("portugal-"+f)).read_bytes()).hexdigest()
              for k,f in (("input","inputs.json"),("places","places.geojson"),("design","design.json"),("flow","water-test.json")))
          and pt["profile"]["datedAbove"] is False and pt["arade"]["eventIdentified"] is False
          and pt["neck"]["east1250Widths4and8"]["20"][0][0]==2.06
          and pt["relief"]["ola"]["runs"]["100"]["links"]["4"]["east1250"][0]==4.91
          and pt["coevalBlockage"]==result["coevalBlockage"]=="unknown"
          and pt["independentTransmission"]==result["independentTransmission"]=="not-established",
          "Keep the road sensitivity, placement below contact and competing sediment ages")

    result = data("current-finding")["banasa"]
    ledger, audit = data("banasa-ledger"), data("banasa-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 16 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["quiet"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("inventory","silver","money","optical-change"))
          and tests["port"]["declaredState"] == tests["rim"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Banasa: missing surface water or repeated texts cannot identify the city")
    record = data("banasa-check")
    layer = record["levelVI"]
    check(all(record[k+"Sha256"]==sha256((phase/("banasa-"+f)).read_bytes()).hexdigest()
              for k,f in (("input","inputs.json"),("places","places.geojson"),("design","design.json")))
          and layer["silverUnit"]==result["silverUnit"]==21 and layer["punicUnit"]==19
          and layer["rimUnit"] is result["rimUnit"] is layer["eventDate"] is None
          and layer["populatedRows"]==8 and layer["unfiredAgreement"] is False
          and record["water"]["radar"]["cells"]["BAN-100"]==[0,0,78]
          and record["water"]["scenes"]["wet"]["cells"]["BAN-100"][:2]==[78,0]
          and record["portLoss"]==result["portLoss"]=="unknown"
          and record["independentTransmission"]==result["independentTransmission"]=="not-established",
          "Keep conflicting contexts, dates and unavailable pixels separate")

    result = data("current-finding")["motya"]
    ledger, audit = data("motya-ledger"), data("motya-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 21 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["detector"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("name","order","st2","st8","duplicate"))
          and tests["water"]["declaredState"] == tests["transmission"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Motya: do not infer a geological loss from a naval obstruction")
    mo,receipt = data("motya-check"),data("discovery-003-draw")
    check(mo["inputSha256"]==sha256((phase/"motya-inputs.json").read_bytes()).hexdigest()
          and mo["placesSha256"]==sha256((phase/"motya-places.geojson").read_bytes()).hexdigest()
          and mo["rates"]["2"]["withinSample"] is False and mo["eventIdentified"] is False
          and mo["waterways"]["profiles"]["east"]["printedMinusArithmetic"]==40
          and mo["datedHarbourLoss"]==result["datedHarbourLoss"]=="unknown"
          and mo["independentTransmission"]==result["independentTransmission"]=="not-established"
          and mo["draw"]==receipt and receipt["id"]==result["draw"]=="D003"
          and receipt["poolSha256"]==sha256((phase/"discovery-003-pool.json").read_bytes()).hexdigest()
          and int(receipt["seed"],16)%8==receipt["index"]==7
          and data("discovery-003-pool")["eligible"][7]==receipt["selected"],
          "Preserve the Sebou draw, elevation conflict and mismatched core depth")

    result = data("current-finding")["troad"]
    ledger, audit = data("troad-ledger"), data("troad-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 20 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["missing"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("join","attribution","local","sill","scale","mud"))
          and tests["port"]["declaredState"] == tests["copy"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Troy: distinguish authors, excerpts, overlap and weak silence")
    tr,gr = data("troad-check"),data("troad-greek")
    check(all(tr[k+"Sha256"]==sha256((phase/("troad-"+name)).read_bytes()).hexdigest()
              for k,name in [("input","inputs.json"),("places","places.geojson"),("greek","greek.json")])
          and gr["designSha256"] == sha256((phase/"troad-design.json").read_bytes()).hexdigest()
          and gr["spans"]["PIHMG"] == [["tlg0059.tlg004",951,19099,20049,"109b","111d"]]
          and tr["water"]["ancientTemperatures"] == "unknown" and tr["ridge"]["datedObstruction"] is False
          and tr["independentAccount"] == result["independentAccount"] == "not-established"
          and tr["borrowing"] == result["borrowing"] == "unknown",
          "Geography is not an itinerary, and the spring reports do not date a loss")

    result = data("current-finding")["epistle"]
    ledger, audit = data("epistle-ledger"), data("epistle-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 17 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["missing"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("lead","register","profiles","positive"))
          and tests["contact"]["originFamilyCount"] == 2 and result["contact"] is True
          and tests["closure"]["declaredState"] == tests["saiganthe"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Separate documentary contact from identity, place name and maritime loss")
    letters = data("epistle-check")
    series = letters["chart"]["series"]
    check(letters["inputSha256"] == sha256((phase/"epistle-inputs.json").read_bytes()).hexdigest()
          and letters["placesSha256"] == sha256((phase/"epistle-places.geojson").read_bytes()).hexdigest()
          and series["N-1086"]["nearest"] == [33,5,1,1,2,1,1] and not series["MN-5017/5018"]["compatible"]
          and letters["water"]["unobservedMetres"] == 16 and letters["water"]["lossDate"] == "unknown"
          and letters["namedLoss"] == result["namedLoss"] == "not-established"
          and letters["saiganthe"] == result["saiganthe"] == "unresolved",
          "Do not infer a named voyage from the amphora chart or date a closure through a core gap")

    result = data("current-finding")["wells"]
    ledger, audit = data("wells-ledger"), data("wells-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 18 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["missing"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("authors","codes","denominator","inventory"))
          and tests["cause"]["declaredState"] == tests["use"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Gades: separate reports, animal ages and water use")
    wells = data("wells-check")
    air = wells["dates"]["air"]["IntCal20"]
    check(wells["inputSha256"] == sha256((phase/"wells-inputs.json").read_bytes()).hexdigest()
          and wells["placesSha256"] == sha256((phase/"wells-places.geojson").read_bytes()).hexdigest()
          and data("wells-inputs")["designSha256"] == sha256((phase/"wells-design.json").read_bytes()).hexdigest()
          and air["Beta-591064"] == air["Beta-540789"] and air["UE39"]["pre347"] < .02
          and wells["timing"]["stations"]["petri"]["events"] == 1411
          and wells["wellAssociation"] == result["wellAssociation"] == "unknown"
          and wells["harbourPassage"] == result["harbourPassage"] == "unknown",
          "No independent pre-Platonic well to quay link")

    result = data("current-finding")["villar"]
    ledger, audit = data("villar-ledger"), data("villar-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 16 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["missing"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("object","jar","tags","radar"))
          and all(tests[n]["declaredState"]=="unknown" for n in ("tie","island","port"))
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Villar: do not infer a lost port from an anchor, a shell layer, a map point or two dependent publications")
    cv = data("villar-check")
    draw = data("discovery-002-draw")
    check(cv["inputSha256"] == sha256((phase/"villar-inputs.json").read_bytes()).hexdigest()
          and cv["placesSha256"] == sha256((phase/"villar-places.geojson").read_bytes()).hexdigest()
          and draw["poolSha256"] == sha256((phase/"discovery-002-pool.json").read_bytes()).hexdigest()
          and cv["draw"] == draw and draw["id"] == result["draw"] == "D002"
          and int(draw["seed"],16)%8 == draw["index"] == 6
          and data("discovery-002-pool")["pool"][6] == draw["selected"]
          and cv["core"]["directDatesInE1"] == [] and cv["datedBedTie"] == result["datedBedTie"] == "unknown"
          and set(cv["dates"]) == {"231710","231711"}
          and all(r["hole"]=="MAL-CV-2" and len(r["runs"][0]["hpdCalBP"])==2 for r in cv["dates"].values()),
          "Preserve the independent draw, core identities and alternate calendar ranges")

    result = data("current-finding")["attica"]
    ledger, audit = data("attica-ledger"), data("attica-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 15 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["missing"]["silenceStrength"] == "weak" and tests["number"]["declaredState"] == "contradicted"
          and all(tests[n]["originFamilyCount"]==1 for n in ("panel","similar","false","cargo"))
          and tests["source"]["declaredState"] == result["cadizObjectOrigin"] == "unknown"
          and tests["war"]["declaredState"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Attica: verify archival identity, reference controls and independent transmission")
    at, chemistry = data("attica-check"), data("attica-chemistry")
    check(at["inputSha256"] == sha256((phase/"attica-inputs.json").read_bytes()).hexdigest()
          and at["placesSha256"] == sha256((phase/"attica-places.geojson").read_bytes()).hexdigest()
          and at["chemistrySha256"] == sha256((phase/"attica-chemistry.json").read_bytes()).hexdigest()
          and chemistry["AthensSamplesInThisPanel"] == 0 and chemistry["publishedFabric"]["PAB 18/157"] == "FG6"
          and chemistry["simpleLog"]["comparisons"]["PAB 18/157"][0] == "Cadiz"
          and at["datedWesternContact"] is result["athensWesternContact"] is True
          and at["passageLossDated"] is result["passageLossDated"] is at["cadizMatchedToAtticID"] is False,
          "Do not transfer Corinth chemistry to Athens or infer a lost passage from a commercial route")

    result = data("current-finding")["guadalete"]
    ledger, audit = data("guadalete-ledger"), data("guadalete-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 15 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["absence"]["silenceStrength"] == "weak" and tests["route"]["originFamilyCount"] == 2
          and all(tests[n]["originFamilyCount"]==1 for n in ("chain","shift","comic","reversal"))
          and tests["closure"]["declaredState"] == result["closure"] == "unknown"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Guadalete: neither a pre-Platonic shell nor a western product name establishes loss of passage")
    gd = data("guadalete-check")
    rows = gd["publishedRows"]
    check(gd["inputSha256"] == sha256((phase/"guadalete-inputs.json").read_bytes()).hexdigest()
          and gd["placesSha256"] == sha256((phase/"guadalete-places.geojson").read_bytes()).hexdigest()
          and len(rows["bySample"]) == result["matched"] == 16 and len(rows["shift"]) == result["shifted"] == 15
          and rows["shiftedShells"] == 10 and rows["shiftedOther"] == 5 and rows["unchanged"] == ["PSM109_4"]
          and rows["bySample"]["PSM108_6"]["raw"] == [2985,50] and gd["s1"]["publishedGapYears"] == [27,34]
          and gd["passageLossDated"] is gd["exactPreprocessingKnown"] is gd["identityEstablished"] is False,
          "Check PSM age columns, omitted rows, non-shell controls and S1 reversal")

    result = data("current-finding")["velez"]
    ledger, audit = data("velez-ledger"), data("velez-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 15 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["absence"]["silenceStrength"] == "moderate"
          and all(tests[n]["originFamilyCount"]==1 for n in ("imports","mark","pair","seal"))
          and tests["seal"]["declaredState"] == result["firstSeal"] == "unknown"
          and tests["closure"]["declaredState"] == result["entranceClosure"] == "unknown"
          and tests["speech"]["declaredState"] == result["localGreekWriting"] == "not-supported"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Vélez: one local deposit or one imported text cannot establish blocked passage or local writing")
    evidence = data("velez-check")
    banks = evidence["catalogue"]
    check(evidence["inputSha256"] == sha256((phase/"velez-inputs.json").read_bytes()).hexdigest()
          and evidence["placesSha256"] == sha256((phase/"velez-places.geojson").read_bytes()).hexdigest()
          and sum(len(r["ids"]) for r in banks.values()) == result["listedRecords"] == 72
          and banks["west"]["marks"] == [[2579,["Griego"]]] and banks["east"]["marks"] == []
          and evidence["markedRecords"] == result["markFields"] == 1 and evidence["indeterminateContexts"] == 61
          and evidence["figure5ManufactureOverlapBCE"] == [400,400] and evidence["mouthClosureDated"] is False
          and evidence["images"]["independentObjectAuthentication"] is False,
          "Check Vélez catalogue denominator, image dependence and manufacturer dates")

    result = data("current-finding")["myous"]
    ledger, audit = data("myous-ledger"), data("myous-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 18 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["absence"]["silenceStrength"] == "moderate"
          and all(tests[n]["originFamilyCount"]==1 for n in ("objects","contrast","rock"))
          and tests["misplaced"]["declaredState"] == "contradicted"
          and tests["dating"]["declaredState"] == result["prePlatoClosure"] == "unknown"
          and tests["collapse"]["declaredState"] == result["groundwaterLoss"] == "not-supported"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Myus: do not infer a lost route or a failed aquifer from ambiguous local observations")
    water = data("myous-check")
    check(water["inputSha256"] == sha256((phase/"myous-inputs.json").read_bytes()).hexdigest()
          and water["placesSha256"] == sha256((phase/"myous-places.geojson").read_bytes()).hexdigest()
          and water["metres"]["myous-bafa"] == 13951 and water["metres"]["myous-vici"] == 22
          and water["sea"]["model"][2] == [-350,-2.81,-1.1,-2.36,-1.46]
          and water["controls"]["plateLetterAndInventoryMatches"] == 6
          and water["controls"]["waterFailureEstablished"] is water["controls"]["closureDated"] is False,
          "Check datum choices, regional core separation and Acropolis plate references")

    result = data("current-finding")["euboea"]
    ledger, audit = data("euboea-ledger"), data("euboea-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 18 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["id-gap"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("witness","translation","drift"))
          and tests["held"]["declaredState"] == "unknown" and tests["return"]["declaredState"] == "supported"
          and tests["event"]["declaredState"] == tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Atalante: multiple copies do not multiply testimony; distinguish later use from continuity")
    witness, ages = data("euboea-check"), data("euboea-ages")
    check(witness["inputSha256"] == ages["inputSha256"] == sha256((phase/"euboea-inputs.json").read_bytes()).hexdigest()
          and [r["cityInManualReading"] for r in witness["folios"]] == [False,True]
          and witness["X2"]["approxDistanceM"] == 106.1 and result["landLoss"] == "Orobiai"
          and result["englishNameMatchesOnlineLatin"] is result["dateOfTConfirmed"] is result["commonVerticalLog"] is False
          and ages["event426"]["centralDeltaRIfRaw"] == -388 and len(ages["T"]) == 6
          and ages["T"]["raw"]["formedByEndOfSignedYear"]["-426"] < .0001
          and ages["T"]["undo320"]["formedByEndOfSignedYear"]["-426"] > .3
          and witness["demonstratedTransmission"] is result["transmissionDemonstrated"] is False,
          "Check the Locrian name, separated cliff samples and marine input convention")

    result = data("current-finding")["tahaddart"]
    ledger, audit = data("tahaddart-ledger"), data("tahaddart-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 15 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["wetwood"]["silenceStrength"] == "weak" and tests["room-use"]["originFamilyCount"] == 1
          and tests["deadline"]["declaredState"] == "contradicted" and result["shellDeadlineWithdrawn"] is True
          and tests["closure"]["declaredState"] == result["inletClosureBeforePlato"] == "unknown"
          and tests["name"]["declaredState"] == result["pontion"] == "unknown"
          and tests["identity"]["declaredState"] == tests["marine"]["declaredState"] == result["identity"] == "not-supported",
          "Tahaddart: dates of shells and missing riparian wood cannot date closure or identify a lost town")
    samples, ages = data("tahaddart-check"), data("tahaddart-ages")
    sm2 = data("western-morocco-chronology-test")["tahaddartKouass"]["events"][1]
    check(samples["inputSha256"] == sha256((phase/"tahaddart-inputs.json").read_bytes()).hexdigest()
          and samples["samplesSha256"] == ages["samplesSha256"] == sha256((phase/"tahaddart-samples.json").read_bytes()).hexdigest()
          and ages["spainSha256"] == sha256((phase/"rajaldabas-chronology.json").read_bytes()).hexdigest()
          and ages["spanIntersectionAllFour"] is None and ages["intersectionOfEnvelopes"] == [2983,2933]
          and -ages["oldest214MinusYoungestSpanishComparisonBP"] == result["publishedEndpointDifferenceYears"] == 213
          and sm2["synchronizesWithKouassUrbanism"] is None and sm2["shellEnvelopeBce"] == [1494,605]
          and samples["profiles"][1]["missingSand"] == 25 and samples["profiles"][1]["above70"] == 14
          and all(samples["lags"][k][1]["best"]["lag_cm"] == -25 for k in ("Zr","Rb")),
          "Check the two depth systems and the direction of reworking before comparing events")

    result = data("current-finding")["canal"]
    ledger, audit = data("sybaris-ledger"), data("sybaris-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 18 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["miss"]["silenceStrength"] == "weak"
          and all(tests[n]["originFamilyCount"]==1 for n in ("canal","partner","wood"))
          and tests["knowledge"]["declaredState"] == result["persianWorksInLaws"] == "supported"
          and tests["copy"]["declaredState"] == result["specificBorrowing"] == "unknown"
          and tests["flood"]["declaredState"] == result["sybarisDiversionBeforePlato"] == "unknown"
          and tests["islands"]["declaredState"] == "contradicted"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported"
          and result["directFloodDate"] is result["independentTreatyPartner"] is False,
          "Do not promote author knowledge, word proximity or a restored name to historical identity")
    text, numbers = data("sybaris-greek"), data("sybaris-check")
    check(text["inputSha256"] == numbers["inputSha256"] == sha256((phase/"sybaris-inputs.json").read_bytes()).hexdigest()
          and text["normalizedTokens"] == 2629309 and text["panelEditions"] == 255
          and sum(map(len,text["sectionSHA256"].values())) == 69
          and text["triremeWindowCounts"] == {"12":3,"25":4,"75":13,"250":30}
          and sum(map(len,text["islandMainland24"].values())) == 6
          and [r["n"] for r in numbers["rateTest"] if not r["agreesAllowingRounding"]] == [29]
          and numbers["crosswalk"] == {"Ly-878":24,"Ly-879":29}
          and numbers["athenianHeading"]["partnerIdentifiedBySurvivingHeading"] is False
          and numbers["eventDated"] is numbers["diversionDemonstrated"] is numbers["transmissionProven"] is False,
          "Check the Sibari assays, accession references and wider rhetorical controls")

    result = data("current-finding")["strata"]
    ledger, audit = data("strata-ledger"), data("strata-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 16 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["miss"]["silenceStrength"] == "weak"
          and tests["storm"]["originFamilyCount"] == tests["tank"]["originFamilyCount"] == 1
          and tests["access"]["declaredState"] == result["montillaRiverAccess"] == "unknown"
          and tests["transfer"]["declaredState"] == result["barbesulaTransfer"] == "not-supported"
          and tests["dating"]["declaredState"] == tests["event"]["declaredState"] == "not-supported"
          and tests["identity"]["declaredState"] == result["identity"] == "not-supported"
          and result["southernChannelUntested"] is True and result["ue209bPrePlatoEstablished"] is False
          and result["directEventDate"] is False, "Recheck opposed banks, object attribution and event ages")
    replay = data("strata-check")
    check(replay["inputSha256"] == sha256((phase/"strata-inputs.json").read_bytes()).hexdigest()
          and len(replay["ageOfMaterialOnly"]) == result["materialAges"] == 21
          and replay["table"]["G2"]["printedSeparationYears"] == 5140
          and replay["table"]["printedEndpointGapsYears"]["M7_to_M1"] == 1666
          and replay["publishedLevelComparison"]["differenceM"] == 0.6
          and replay["harbourProven"] is replay["eventDated"] is replay["transmissionProven"] is False,
          "Montilla: dated organic material is not a dated harbour")

    result = data("current-finding")["prado"]
    ledger, audit = data("prado-ledger"), data("prado-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 14 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["miss"]["silenceStrength"] == "weak" and tests["plans"]["originFamilyCount"] == 1
          and tests["occupation"]["declaredState"] == "contradicted" and result["earlyRocadilloReported"] is True
          and tests["s7"]["declaredState"] == result["s7Concordance"] == "unknown"
          and tests["event"]["declaredState"] == tests["identity"]["declaredState"] == result["identity"] == "not-supported",
          "Prado: separate early occupation, continuity and event age")
    survey, ages = data("prado-check"), data("prado-ages")
    check(survey["inputSha256"] == ages["inputSha256"] == sha256((phase/"prado-inputs.json").read_bytes()).hexdigest()
          and survey["comparison"]["reportedDirectAge"] is None and result["eventDirectAge"] is None
          and survey["survey"]["WGS84"]["arrangements"] == 40320
          and survey["survey"]["ED50"]["bestMaximumPairErrorM"] > 1100
          and ages["eventAgeDetermined"] is False and ages["pair"]["plantMinusOysterBP"] == 2660
          and ages["shells"]["87/16"]["guadiaro"]["labSD"] == 100,
          "Prado: check geodetic or age assumptions")

    followup = data("current-finding")["samian_followup"]
    ledger, audit = data("samos-ledger"), data("samos-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 14 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["miss"]["silenceStrength"] == "weak" and tests["heading"]["originFamilyCount"] == 1
          and tests["heading"]["declaredState"] == tests["core"]["declaredState"] == "contradicted"
          and tests["synchrony"]["declaredState"] == followup["synchronousDeposit"] == "not-supported"
          and tests["traveller"]["declaredState"] == followup["carrier"] == "unknown"
          and tests["move"]["declaredState"] == followup["carteiaClosure"] == "not-supported"
          and tests["identity"]["declaredState"] == followup["identity"] == "not-supported"
          and followup["S7ProfileVerified"] is False, "Recheck Samian attribution, late names or closure")
    findings = data("samos-check")
    check(findings["inputSha256"] == sha256((phase/"samos-inputs.json").read_bytes()).hexdigest()
          and findings["combKeys"]["inWellG"] == followup["wellGCombKeys"] == ["E 89"]
          and findings["combKeys"]["motifConflict"] == ["E 62","E 90","E 128"]
          and findings["timing"]["minimalOffsetMarker"] == [639,638]
          and "3.2.14 editorial note" in data("samos-text")["text"]["Strabo"]["checks"],
          "Recheck catalogue boundaries, date markers and Strabo apparatus")

    delta = data("current-finding")["samian_delta"]
    ledger, audit = data("delta-ledger"), data("delta-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    tests = {c["claimId"]: c for c in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(tests) == len(ledger["claims"]) == 14 and ledger["completion"]["asserted"] is False
          and {c["id"]: c["state"] for c in ledger["claims"]} == {k:v["declaredState"] for k,v in tests.items()}
          and tests["object"]["originFamilyCount"] == tests["clock"]["originFamilyCount"] == 1
          and tests["miss"]["silenceStrength"] == "weak" and tests["master"]["declaredState"] == "unknown"
          and tests["event"]["declaredState"] == tests["donor"]["declaredState"] == delta["donor"]
          == tests["identity"]["declaredState"] == delta["identity"] == "not-supported"
          and delta["identifiedCarrier"] is False and delta["identifiedDisaster"] is False,
          "Samos: keep object, message, disaster and master separate")
    track, words, lines = data("delta-track"), data("delta-words")["coverage"], data("delta-papyrus")
    check(track["sourceSha256"][0] == sha256((phase/"delta-inputs.json").read_bytes()).hexdigest()
          and track["sourceSha256"][1] == sha256((phase/"bar-check.json").read_bytes()).hexdigest()
          and track["recordingAtBar"] == delta["acousticCoverage"] == "unknown"
          and track["toWindowM"] == delta["publishedRouteToCropM"] == 12359.9
          and track["casts"]["within500m"] == 108 and track["casts"]["over500m"] == {"05-4":77832.3}
          and [t["chapter"] for t in words["exactHits"]] == ["2.113","4.152"]
          and words["total"]["runningTextChapterDivisions"] == 1577
          and lines["labelOverlapMultiset"]["rectoPalWithVersoPal"] == 347,
          "Check published track, whole-work search or duplicated line labels")

    bar = data("current-finding")["outer_bar"]
    bar_ledger, bar_audit = data("bar-ledger"), data("bar-audit")
    encoded = json.dumps(bar_ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    br = {c["claimId"]: c for c in bar_audit["claimResults"]}
    result = data("bar-check")
    check(sha256(encoded.encode()).hexdigest() == bar_audit["inputSha256"]
          and bar_audit["toolFiles"] == report["toolFiles"] and bar_audit["gate"] == "pass"
          and bar_audit["summary"]["error"] == bar_audit["summary"]["warning"] == 0
          and len(br) == len(bar_ledger["claims"]) == 9
          and {c["id"]: c["state"] for c in bar_ledger["claims"]} == {k:v["declaredState"] for k,v in br.items()}
          and br["origins"]["originFamilyCount"] == br["date"]["originFamilyCount"] == 1
          and br["gap"]["silenceStrength"] == "weak" and br["river"]["declaredState"] == "contradicted"
          and br["identity"]["declaredState"] == bar["identity"] == br["change"]["declaredState"] == "not-supported"
          and bar_ledger["completion"]["asserted"] is False and bar["identifiedAncientClosure"] is False
          and bar["surveyedApproachAge"] == "unknown"
          and result["inputSha256"] == sha256((phase/"bar-inputs.json").read_bytes()).hexdigest()
          and [result["alignments"][k]["gates"]["G4"]["crossM"] for k in ("bon","jer")]
          == bar["historicalOffsetM"] == [1024.2,1085.4],
          "Outer bar: channel change, chronology or source audit changed")
    outlets = data("current-finding")["outlets"]
    source, comparison = data("sill-ledger"), data("sill-audit")
    raw = json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    states = {r["claimId"]: r for r in comparison["claimResults"]}
    check(comparison["inputSha256"] == sha256(raw.encode()).hexdigest()
          and comparison["gate"] == "pass" and comparison["toolFiles"] == report["toolFiles"]
          and comparison["summary"]["error"] == comparison["summary"]["warning"] == 0
          and len(states) == len(source["claims"]) == len(comparison["claimResults"]) == 12
          and {r["id"]: r["state"] for r in source["claims"]} == {k: v["declaredState"] for k, v in states.items()}
          and source["completion"]["asserted"] is False
          and states["match"]["silenceStrength"] == "weak" and states["reuse"]["originFamilyCount"] == 1
          and states["well"]["declaredState"] == outlets["historicalWellIdentity"] == "unknown"
          and states["transport"]["declaredState"] == outlets["easternNavigation"] == "unknown"
          and states["identity"]["declaredState"] == outlets["identity"] == "not-supported"
          and states["breach"]["declaredState"] == "not-supported" and not outlets["prePlatoBreachDated"],
          "Outlet test: unproved chronology, well identity or navigation")
    rev, comp, tests = data("curve98-check"), data("curve98-design"), data("curve98-robustness")
    logs = data("sill-check")
    def pin(name):
        return sha256((phase/(name+".json")).read_bytes()).hexdigest()
    check(logs["inputsSha256"] == pin("sill-inputs") and logs["referencesSha256"] == pin("cartare-map")
          and logs["section"]["logs"]["A4"]["reportedLengthM"] == 14
          and logs["coverage"]["distinctWaterIds"] == 61 and logs["coverage"]["missingDepth"] == 12
          and rev["inputSha256"] == pin("curve98-inputs") and rev["assaysSha256"] == pin("breach-dates")
          and tests["designSha256"] == pin("curve98-design")
          and tests["resultSha256"] == comp["sha256"] == pin("curve98-check")
          and tests["gate"] == "pass" and tests["classification"] == "inconclusive-empty-run"
          and len(rev["tested"]) == 24 and rev["2019Table3"]["unique"] == 18
          and len(data("breach-dates")["assays"]) == outlets["reusedAssays"] == 5
          and sum(abs(v) <= 2 for pair in rev["minusPublishedOldYoung"][rev["target"]].values()
                  for v in pair) == outlets["oldEndpointsReplayedWithinTwoYears"] == 9
          and rev["fits"]["within2on10"] == [], "Outlet test: section, source count or old date replay changed")
    current = data("current-finding")["water"]
    ledger, audit = data("water-ledger"), data("water-audit")
    serial = json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    claims = {r["claimId"]: r for r in audit["claimResults"]}
    check(sha256(serial.encode()).hexdigest() == audit["inputSha256"]
          and audit["gate"] == "pass" and audit["toolFiles"] == report["toolFiles"]
          and audit["summary"]["error"] == audit["summary"]["warning"] == 0
          and len(claims) == len(audit["claimResults"]) == len(ledger["claims"]) == 12
          and {row["id"]: row["state"] for row in ledger["claims"]}
          == {k: v["declaredState"] for k, v in claims.items()}
          and ledger["completion"]["asserted"] is False
          and claims["inventory"]["silenceStrength"] == "weak"
          and claims["epic"]["originFamilyCount"] == 1
          and claims["width"]["declaredState"] == claims["dates"]["declaredState"] == "contradicted"
          and claims["access"]["declaredState"] == claims["supply"]["declaredState"] == current["local_pair"] == "unknown"
          and claims["identity"]["declaredState"] == current["identity"] == "not-supported"
          and claims["event"]["declaredState"] == "not-supported" and current["contemporaneous_sill_known"] is False,
          "Water: claims, source lineage or unresolved evidence changed")
    records, text = data("water-inventory"), data("water-text")
    scenario = text["geometry"]["scenarios"]
    check(records["completeness"]["joinedRows"] == records["completeness"]["serviceCount"] == 581
          and [r["declaration"] for r in records["sanlucarDeBarrameda"]["records"]] == ["MI", "MI"]
          and records["bonanzaStation"]["differencesM"]["localObservedMeanAboveChartZero2018"] == 1.489
          and sum(len(r["checks"]) for r in text["text"].values()) == 13
          and len(scenario) == 4 and min(r["spansKm"]["landToLandDiameter"] for r in scenario) == 3.3075,
          "Water: register, datum or literary scale mismatch")
    tide, design, result = data("water-tides"), data("water-design"), data("water-robustness")
    check(tide["inputSha256"] == records["inputsSha256"] == checksum("inputs")
          and design["sha256"] == result["resultSha256"] == checksum("tides")
          and result["designSha256"] == checksum("design") and result["gate"] == "pass"
          and result["classification"] == current["depth_screen"] == "model-sensitive"
          and len(result["runs"]) == 14 and sum(r["targetFits"] for r in result["runs"]) == 8
          and set(tide["models"]) == {"2200BP", "4000BP"}
          and [tide["models"][k]["sillM"]["0.25"]["0.60 m"]["pct"] for k in ("2200BP", "4000BP")] == [31.99, 27.85]
          and all(row["sillM"]["0.25"]["1.50 m"]["pct"] == 0 for row in tide["models"].values()),
          "Water: stale inputs or clearance scenarios")
