"""Fetch only selected large source files from the private Atlantis archive."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT/"sources/cache/open-data"
INDEX = ROOT/"sources/open-data-manifest.json"
CONFIG = ROOT/"sources/cache/validation/archive-host.txt"
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ClearAllForwardings=yes", "-o", "ConnectTimeout=8"]
REMOTE = "work/atlantis-data/open-data"


def read_index(path=INDEX):
    doc = json.loads(path.read_bytes())
    if (doc["version"], doc["collection"], doc["algorithm"]) != (1, "open-data", "sha256"):
        raise ValueError("Check archive metadata")
    files = {}
    for name, size, checksum in doc["files"]:
        if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./-]*", name)
                or any(not part or part.startswith(".") or part == "node_modules" for part in name.split("/"))
                or name in files or type(size) is not int or size < 1
                or not re.fullmatch("[0-9a-f]{64}", checksum)):
            raise ValueError(f"Invalid entry: {name}")
        files[name] = (size, checksum)
    if not files:
        raise ValueError("Empty archive index")
    return files


def host():
    alias = CONFIG.read_text().strip()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", alias):
        raise ValueError("Expected a single SSH alias")
    return alias


def choose(files, selection):
    if not selection:
        return files
    picked = {}
    for token in selection:
        matches = {k: v for k, v in files.items() if k == token or k.startswith(token.rstrip("/")+"/")}
        if not matches:
            raise ValueError("No matching file or directory: "+token)
        picked.update(matches)
    return picked


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate(path, spec):
    size, digest = spec
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size or sha(path) != digest:
        raise ValueError(f"Source mismatch: {path}")


def verify_remote(files):
    receipt = "".join(f"{h}  ./{name}\n" for name, (_, h) in files.items())
    cmd = f"cd {REMOTE} && shasum -a 256 -c -"
    result = subprocess.run([*SSH, host(), cmd], input=receipt, text=True, capture_output=True)
    if result.returncode or result.stdout.splitlines() != [f"./{k}: OK" for k in files]:
        raise ValueError("Remote SHA-256 check failed: "+result.stderr[:250])
    print(f"Verified {len(files)} remote files against the local index.")


def check_path(root, name):
    path = root/name
    if root.is_symlink() or path.is_symlink() or path.resolve() != root.resolve()/name:
        raise ValueError(f"Refusing link: {path}")
    return path


def fetch(files, root):
    root.mkdir(exist_ok=True, parents=True)
    missing = {}
    for name, spec in files.items():
        dest = check_path(root, name)
        if dest.exists():
            validate(dest, spec)
        else:
            missing[name] = spec
    need = sum(n for n, _ in missing.values())
    if not missing:
        print("All selected sources already verified locally.")
        return
    if shutil.disk_usage(root).free < need + 128*1024**2:
        raise ValueError("Insufficient free space; restore a smaller group or choose --to on another volume")
    with tempfile.TemporaryDirectory(prefix=".fetch-", dir=root) as tmp:
        stage = Path(tmp)
        names = stage/".requested"
        names.write_text("".join(n+"\n" for n in missing))
        subprocess.run(["rsync", "-rt", "--files-from="+str(names), "-e", " ".join(SSH),
                        f"{host()}:{REMOTE}/", str(stage)+"/"], check=True)
        for name, spec in missing.items():
            validate(check_path(stage, name), spec)
        for name in missing:
            dest = check_path(root, name)
            dest.parent.mkdir(exist_ok=True, parents=True)
            os.link(stage/name, dest)
    print(f"Restored {len(missing)} verified files ({need:,} bytes) to {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["list", "verify-remote", "restore"])
    parser.add_argument("names", nargs="*", help="relative file or directory under open-data")
    parser.add_argument("--all", action="store_true", help="explicitly restore the entire archive")
    parser.add_argument("--to", type=Path, default=CACHE, help="restore root (default: project cache)")
    args = parser.parse_args()
    if args.action == "restore" and not args.names and not args.all:
        parser.error("Choose a file or directory, or specify --all")
    if args.all and args.names:
        parser.error("Use --all or explicit selections, not both")
    files = choose(read_index(), args.names)
    if args.action == "verify-remote":
        verify_remote(files)
    elif args.action == "restore":
        fetch(files, args.to.absolute())
    else:
        for name, (size, _) in files.items():
            print(f"{size:>12,}  {name}")
        print(f"{len(files)} files, {sum(n for n, _ in files.values()):,} bytes")


if __name__ == "__main__":
    main()
