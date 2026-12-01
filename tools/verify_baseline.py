"""Read-only baseline integrity and ledger checks. Never starts CAD or Rhino."""
import argparse
import ast
import collections
import hashlib
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-root", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    base = root / "baseline/2026-12-01"
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    manifest = read(base / "import-manifest.json")
    paths = set()
    for item in manifest["files"]:
        rel = item["repository_path"]
        check(rel not in paths, "duplicate imported path: " + rel)
        paths.add(rel)
        p = (root / rel).resolve()
        check(p.is_relative_to(root.resolve()), "path escapes repository: " + rel)
        if not p.is_file():
            errors.append("missing imported file: " + rel)
            continue
        check(digest(p) == item["sha256"], "imported hash mismatch: " + rel)
        if p.suffix == ".py":
            try:
                ast.parse(p.read_text(encoding="utf-8-sig"), filename=rel)
            except (SyntaxError, UnicodeError) as ex:
                errors.append("Python syntax: " + rel + " " + str(ex))
        if args.local_root:
            source = args.local_root / item["source_relative_path"]
            check(source.is_file() and digest(source) == item["sha256"],
                  "local source mismatch: " + item["source_relative_path"])

    for folder in (base / "code", base / "evidence"):
        for path in folder.rglob("*"):
            if path.is_file():
                check(path.relative_to(root).as_posix() in paths,
                      "unmanifested baseline file: " + str(path))

    e = base / "evidence"
    l01 = e / "rhino-pilot/runs/L01-20261201-R1/review"
    acceptance = read(l01 / "qa/acceptance.json")
    candidates = read(l01 / "candidate-ledger.json")
    results = read(l01 / "qa/candidate-results.json")
    spec = read(l01 / "components.json")
    rb = read(l01 / "qa/readback.json")
    counts = acceptance["candidates"]
    check(counts["input"] == sum(counts[k] for k in ("success", "pending", "excluded", "failed")),
          "L01 candidate reconciliation")
    check(len(candidates) == counts["input"], "L01 candidate count")
    ids = [x["id"] for x in candidates]
    check(len(set(ids)) == len(ids), "duplicate candidate IDs")
    check(set(ids) == {x["id"] for x in results}, "candidate result coverage")
    result_counts = collections.Counter(x["result"].lower() for x in results)
    for key in ("success", "pending", "excluded", "failed"):
        check(result_counts[key] == counts[key], "result count: " + key)
    check(len(spec["bodies"]) == len(rb["objects"]) == acceptance["model_breps"], "L01 body counts")
    check({b["id"] for b in spec["bodies"]} == set(rb["objects"]), "L01 body readback IDs")
    check(all(o["passed"] for o in rb["objects"].values()), "recorded body readback failed")
    check(len(spec["reference"]) == len(rb["reference"]) == acceptance["L02_reference_count"], "reference counts")
    check(len(rb["locator_check"]) == acceptance["locator_only"], "locator counts")
    check(all(rb["locator_check"].values()), "recorded locator missing")
    check(len(spec["openings"]) == len(rb["openings"]) == acceptance["opening_checks"], "opening counts")
    check(all(o["passed"] for o in rb["openings"].values()), "recorded opening check failed")
    check(len(rb["overlaps"]) == acceptance["positive_intersection_pairs"], "overlap record count")
    check(rb["units"] == "Millimeters", "unexpected recorded units")

    p1 = read(e / "rhino-pilot/runs/P0P1-20261201-194156/P1-review/qa/acceptance.json")
    for key in ("physical", "openings"):
        c = p1[key]
        check(c["input"] == sum(c[k] for k in ("SUCCESS", "PENDING", "EXCLUDED", "FAILED")), "P1 " + key)
    t9 = read(e / "architecture-t9-read-20261201/read_summary.json")
    check(sum(t9["custom_types"].values()) == t9["resolved_custom_objects"], "T9 custom count")
    check(t9["property_read_attempts"] == t9["property_values_read"] + sum(t9["property_read_errors"].values()),
          "T9 property count")
    check(t9["string_decoder_crosscheck_mismatches"] == 0, "T9 text crosscheck")
    p02 = read(e / "P02-recovery-20261201/offline-output/verification.json")
    check(p02["dxf_reopens"] and p02["dxf_audit_errors"] == 0, "P02 recorded DXF check")
    check(p02["complete_recovery"] is False, "P02 completeness limitation erased")

    assets = read(base / "local-assets.json")
    local_checked = 0
    if args.local_root:
        for item in assets["files"]:
            source = args.local_root / item["source_relative_path"]
            check(source.is_file() and digest(source) == item["sha256"], "local asset mismatch: " + str(source))
            local_checked += 1
    output = dict(status="FAIL" if errors else "PASS", imported_files=len(paths),
                  local_assets_checked=local_checked, l01_candidates=counts,
                  l01_recorded_breps=acceptance["model_breps"],
                  runtime_reexecuted=False, semantic_acceptance=False, errors=errors)
    print(json.dumps(output, ensure_ascii=True, indent=2))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
