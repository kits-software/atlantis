"""Exercise the installed epistemic tool against the real ledger and deliberate overclaims."""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PHASE = Path(__file__).resolve().parents[1] / "research/phase2"
CHALLENGES = {
    "passage": ({"state": "supported"}, "unsupported-state"),
    "bone-link": ({"type": "absence"}, "unsupported-state"),
    "inventory": ({"corroborated": True}, "false-corroboration"),
    "event": ({"state": "supported"}, "causal-gate"),
    "identity": ({"state": "supported"}, "identity-gate-failure"),
}


def challenge(tool):
    original = json.loads((PHASE / "gades-ledger.json").read_text(encoding="utf-8"))
    results = {}
    with tempfile.TemporaryDirectory(prefix="gades-challenge-") as directory:
        folder = Path(directory)
        for key in ["baseline", *CHALLENGES]:
            ledger = copy.deepcopy(original)
            if key != "baseline":
                changes, expected = CHALLENGES[key]
                row, = (r for r in ledger["claims"] if r["id"] == key)
                row.update(changes)
                if row["type"] == "absence":
                    row["silence"]["inference"] = "supports-absence"
            source, out = folder / f"{key}.json", folder / f"{key}-audit.json"
            source.write_text(json.dumps(ledger, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run([sys.executable, "-B", str(tool), "audit", "--strict",
                                   "--input", str(source), "--out", str(out)], capture_output=True, text=True)
            if not out.is_file() or proc.returncode not in (0, 1):
                raise ValueError(f"{key}: execution failure, not a rejected claim: {proc.stderr[:200]}")
            audit = json.loads(out.read_text(encoding="utf-8"))
            if key == "baseline":
                if proc.returncode or audit["gate"] != "pass":
                    raise ValueError("The original bounded ledger must pass first")
                statuses = {r["claimId"]: r["silenceStrength"] for r in audit["claimResults"]}
                if statuses["bone-link"] != "weak" or statuses["passage"] != "not-testable":
                    raise ValueError("Unexpected baseline treatment of silence")
                results[key] = "pass"
            else:
                index = ledger["claims"].index(row)
                prefix = f"$.claims[{index}]."
                checks = [f for f in audit["findings"] if f["severity"] == "error"
                          and f["code"] == expected and f["path"].startswith(prefix)]
                if proc.returncode != 1 or audit["gate"] != "fail" or not checks:
                    raise ValueError(f"{key}: missing rejection of this claim for {expected}")
                results[key] = expected
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit_tool", type=Path, help="Local trusted path to the skill's epistemic_audit.py")
    print(json.dumps(challenge(parser.parse_args().audit_tool.resolve()), indent=2))
