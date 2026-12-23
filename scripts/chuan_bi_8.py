"""Prepare local files for issue 8 without overwriting existing project data."""
import argparse
import csv
import hashlib
import json
import lzma
import shutil
import tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    root = Path.cwd()
    if not (root / "src/sqli/features.py").is_file():
        raise SystemExit("Run from SQL-INJECTION-TOOLS-Simple")
    processed = root / "data/processed"
    processed.mkdir(parents=True, exist_ok=True)
    manifest = folder / "manifest.json"
    m = json.loads(manifest.read_text(encoding="utf-8-sig"))
    groups = {}
    with tempfile.TemporaryDirectory(dir=processed) as tmp:
        files = [(manifest, processed / manifest.name)]
        for split in ("train", "val", "test"):
            name = split + ".jsonl"
            target = Path(tmp) / name
            counts = Counter()
            groups[split] = set()
            with lzma.open(folder / (name + ".xz")) as inp, target.open("wb") as out:
                for line in inp:
                    obj = json.loads(line)
                    counts[obj["label"]] += 1
                    groups[split].add(obj["group_id"])
                    out.write(line)
            spec = m["split"][split]
            if digest(target) != m["files"][name] or counts != {0: spec["benign"], 1: spec["sqli"]}:
                raise SystemExit("Mismatch: " + name)
            print(name, sum(counts.values()), "SHA-256 OK")
            files.append((target, processed / name))
        for a, b in combinations(groups, 2):
            if groups[a] & groups[b]:
                raise SystemExit(f"Group overlap: {a}, {b}")
        print("Group overlap: 0")
        stress = folder / "bo_100k_v2.csv"
        if stress.exists():
            with stress.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                if next(reader) != ["request", "label", "source", "nhom", "bien_the"] or sum(1 for _ in reader) != 100000:
                    raise SystemExit("Check stress file")
            files.append((stress, root / "data/stress" / stress.name))
            print("Stress: 100000 rows, stored separately")
        for src, dst in files:
            if dst.exists() and digest(dst) != digest(src):
                raise SystemExit(f"Existing file differs, stopped: {dst}")
        for src, dst in files:
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                with src.open("rb") as inp, dst.open("xb") as out:
                    shutil.copyfileobj(inp, out)
        print("READY FOR ISSUE 8")


if __name__ == "__main__":
    main()
