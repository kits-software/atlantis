"""Rebuild or query the disposable local index of phase-two evidence, not the heavy cache."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
DB = ROOT / "sources/cache/atlantis.sqlite3"
APP_ID = 0x41544C53
VERSION = 1

SCHEMA = """
CREATE TABLE studies(
  study TEXT PRIMARY KEY, ledger TEXT UNIQUE NOT NULL, audit TEXT NOT NULL, question TEXT NOT NULL,
  ledger_sha256 TEXT NOT NULL, audit_sha256 TEXT NOT NULL, canonical_sha256 TEXT NOT NULL
);
CREATE TABLE sources(
  study TEXT REFERENCES studies, source_id TEXT, family TEXT NOT NULL, locator TEXT NOT NULL,
  capability TEXT NOT NULL, record TEXT NOT NULL, PRIMARY KEY(study,source_id)
) WITHOUT ROWID;
CREATE TABLE origin_keys(
  study TEXT, source_id TEXT, origin_key TEXT, PRIMARY KEY(study,source_id,origin_key),
  FOREIGN KEY(study,source_id) REFERENCES sources
) WITHOUT ROWID;
CREATE INDEX origin_lookup ON origin_keys(origin_key);
CREATE INDEX family_lookup ON sources(family);
CREATE TABLE claims(
  study TEXT REFERENCES studies, claim_id TEXT, kind TEXT NOT NULL, state TEXT NOT NULL,
  proposition TEXT NOT NULL, next_test TEXT NOT NULL, silence TEXT NOT NULL, audited_families INTEGER NOT NULL,
  record TEXT NOT NULL, audit_result TEXT NOT NULL, PRIMARY KEY(study,claim_id)
) WITHOUT ROWID;
CREATE TABLE evidence(
  study TEXT, claim_id TEXT, position INTEGER, source_id TEXT NOT NULL, relation TEXT NOT NULL,
  locator TEXT NOT NULL, note TEXT NOT NULL, PRIMARY KEY(study,claim_id,position),
  FOREIGN KEY(study,claim_id) REFERENCES claims, FOREIGN KEY(study,source_id) REFERENCES sources
) WITHOUT ROWID;
CREATE INDEX evidence_source ON evidence(study,source_id);
CREATE TABLE documents(path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, body TEXT NOT NULL);
CREATE VIRTUAL TABLE search USING fts5(kind UNINDEXED, path UNINDEXED, label, content,
  tokenize='unicode61 remove_diacritics 2');
CREATE VIEW shared_origins AS
  SELECT origin_key, count(*) AS source_entries, count(DISTINCT study) AS studies
  FROM origin_keys GROUP BY origin_key HAVING count(DISTINCT study)>1;
CREATE VIEW repeated_families AS
  SELECT family, count(*) AS source_entries, count(DISTINCT study) AS studies
  FROM sources GROUP BY family HAVING count(DISTINCT study)>1;
CREATE VIEW trace AS
  SELECT e.study,e.claim_id,c.state,c.proposition,c.silence,e.position,e.relation,e.note,
         e.locator AS passage,s.source_id,s.family,s.locator AS source,c.next_test
  FROM evidence e JOIN sources s USING(study,source_id) JOIN claims c USING(study,claim_id);
CREATE TABLE snapshot(manifest_sha256 TEXT PRIMARY KEY);
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def checked_inputs(root):
    phase = root / "research/phase2"
    manifest = (phase / "manifest.json").read_bytes()
    entries = json.loads(manifest)["artifacts"]
    hashes = {x["path"]: x["sha256"] for x in entries}
    require(len(entries) == len(hashes), "Duplicate manifest path")
    ledgers = {p.relative_to(root).as_posix() for p in phase.glob("*-ledger.json")}
    require(ledgers and ledgers == {p for p in hashes if p.startswith("research/phase2/")
            and p.endswith("-ledger.json")}, "Ledger coverage changed; review and rebuild manifest")
    paths = ledgers | {p.removesuffix("-ledger.json") + "-audit.json" for p in ledgers}
    paths |= {p for p in hashes if p.startswith("research/phase2/") and p.endswith(".md")}
    paths.add("research/expedition-journal.md")
    raw = {}
    for rel in sorted(paths):
        path = (root / rel).resolve()
        require(path.is_relative_to(root / "research") and path.is_file(), f"Invalid input: {rel}")
        content = path.read_bytes()
        require(sha256(content).hexdigest() == hashes.get(rel), f"Stale or missing hash: {rel}")
        raw[rel] = content
    return sha256(manifest).hexdigest(), raw


def unique_by(items, field):
    values = {row[field]: row for row in items}
    require(items and len(values) == len(items) and all(isinstance(s, str) and s.strip() for s in values),
            f"Missing or duplicate {field}")
    return values


def insert_study(db, path, raw):
    audit_path = path.removesuffix("-ledger.json") + "-audit.json"
    ledger, audit = json.loads(raw[path]), json.loads(raw[audit_path])
    study = ledger["caseId"]
    checksum = sha256(canonical(ledger).encode()).hexdigest()
    require(isinstance(study, str) and study and study == audit["caseId"]
            and checksum == audit["inputSha256"] and audit["gate"] == "pass"
            and audit["summary"]["error"] == audit["summary"]["warning"] == 0,
            f"Unbound or failed audit: {path}")
    claims, tests = unique_by(ledger["claims"], "id"), unique_by(audit["claimResults"], "claimId")
    require(claims.keys() == tests.keys(), f"Claim set mismatch: {path}")
    db.execute("INSERT INTO studies VALUES(?,?,?,?,?,?,?)", (
        study, path, audit_path, ledger["question"], sha256(raw[path]).hexdigest(),
        sha256(raw[audit_path]).hexdigest(), checksum))
    sources = unique_by(ledger["sources"], "id")
    for sid, source in sources.items():
        db.execute("INSERT INTO sources VALUES(?,?,?,?,?,?)", (
            study, sid, source["originFamily"], source["locator"], source["capability"], canonical(source)))
        keys = source.get("originKeys", [])
        require(isinstance(keys, list) and all(isinstance(k, str) and k.strip() for k in keys),
                f"Malformed provenance: {study}/{sid}")
        db.executemany("INSERT INTO origin_keys VALUES(?,?,?)", [(study, sid, k) for k in keys])
    for cid, claim in claims.items():
        test = tests[cid]
        require((test["type"], test["declaredState"], test["evidenceCount"]) ==
                (claim["type"], claim["state"], len(claim["evidence"])), f"Audit drift: {study}/{cid}")
        db.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?,?,?,?)", (
            study, cid, claim["type"], claim["state"], claim["proposition"], claim["whatWouldChange"],
            test["silenceStrength"], test["originFamilyCount"], canonical(claim), canonical(test)))
        for pos, edge in enumerate(claim["evidence"], 1):
            require(edge["sourceId"] in sources and edge["relation"] in
                    {"supports", "contradicts", "context", "fails-to-find"}, f"Invalid edge: {study}/{cid}")
            db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?)", (
                study, cid, pos, edge["sourceId"], edge["relation"], edge["locator"], edge["note"]))
        db.execute("INSERT INTO search VALUES('claim',?,?,?)",
                   (path, f"{study}/{cid} [{claim['state']}]", canonical(claim)))

def populate(db, digest, raw):
    db.execute("PRAGMA foreign_keys=ON")
    db.execute(f"PRAGMA application_id={APP_ID}")
    db.execute(f"PRAGMA user_version={VERSION}")
    db.executescript(SCHEMA)
    with db:
        db.execute("INSERT INTO snapshot VALUES(?)", (digest,))
        for path, content in raw.items():
            if path.endswith("-ledger.json"):
                insert_study(db, path, raw)
            elif path.endswith(".md"):
                body = content.decode("utf-8")
                db.execute("INSERT INTO documents VALUES(?,?,?)",
                           (path, sha256(content).hexdigest(), body))
                db.execute("INSERT INTO search VALUES('document',?,?,?)",
                           (path, body.splitlines()[0], body))
        db.execute("INSERT INTO search(search) VALUES('integrity-check')")
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            and not db.execute("PRAGMA foreign_key_check").fetchall(), "SQLite integrity failure")


def open_index(target):
    db = sqlite3.connect(target.resolve().as_uri() + "?mode=ro", uri=True)
    if db.execute("PRAGMA application_id").fetchone()[0] != APP_ID:
        db.close()
        raise ValueError(f"Not an expedition index: {target}")
    return db


def rebuild(root=ROOT, target=DB):
    require(not target.is_symlink(), "Refusing to replace a symlink")
    if target.exists():
        open_index(target).close()
    digest, raw = checked_inputs(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix="index-") as directory:
        staged = Path(directory) / "atlantis.sqlite3"
        db = sqlite3.connect(staged)
        try:
            populate(db, digest, raw)
        finally:
            db.close()
        require(checked_inputs(root)[0] == digest, "Manifest changed during rebuild")
        os.replace(staged, target)


def verify(db, root=ROOT):
    digest, _ = checked_inputs(root)
    require(db.execute("PRAGMA user_version").fetchone()[0] == VERSION
            and db.execute("SELECT manifest_sha256 FROM snapshot").fetchall() == [(digest,)],
            "Stale index. Rebuild after validating the manifest.")


def stats(db):
    return {name: db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            for name in ("studies", "claims", "sources", "origin_keys", "evidence", "documents",
                         "shared_origins", "repeated_families")}


def find(db, term):
    require(term.strip() and len(term) <= 200 and "\x00" not in term, "Enter a short literal phrase")
    phrase = '"' + term.replace('"', '""') + '"'
    return db.execute("""
        SELECT path, label, snippet(search,3,'[',']','…',18)
        FROM search WHERE search MATCH ? ORDER BY rank, path, label LIMIT 20
    """, (phrase,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    for name in ("build", "check", "overlap"):
        cmd.add_parser(name)
    cmd.add_parser("find").add_argument("phrase")
    cmd.add_parser("origin").add_argument("key")
    args = parser.parse_args()
    if args.action == "build":
        rebuild()
    db = open_index(DB)
    try:
        verify(db)
        if args.action in {"build", "check"}:
            print(DB)
            print(json.dumps(stats(db)))
            return
        if args.action == "find":
            rows = find(db, args.phrase)
        elif args.action == "origin":
            rows = db.execute("""
                SELECT study,source_id,family,locator FROM origin_keys JOIN sources USING(study,source_id)
                WHERE origin_key=? ORDER BY study,source_id
            """, (args.key,))
        else:
            rows = db.execute("SELECT * FROM shared_origins ORDER BY studies DESC,source_entries DESC,origin_key")
        print("\t".join(column[0] for column in rows.description))
        for row in rows:
            print("\t".join(" ".join(str(value).split()) for value in row))
    finally:
        db.close()


if __name__ == "__main__":
    main()
