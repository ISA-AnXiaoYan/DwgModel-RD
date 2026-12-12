"""Review normalized readback records without opening or changing a model.

Only the standard library is needed. The input scope and the independently
observed geometry, topology, references and fingerprints belong to the caller.
"""

import argparse
import copy
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

RULE_VERSION = "replication-review/1"
STATES = ("PASS", "FAILED", "UNKNOWN", "PENDING", "EXCLUDED")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a number")
    try:
        if math.isfinite(value):
            return value
    except OverflowError:
        pass
    raise ValueError(f"{label} must be finite")


def _flag(value, label):
    if value is None:
        return "UNKNOWN"
    if type(value) is not bool:
        raise ValueError(f"{label} must be a boolean or null")
    return "PASS" if value else "FAILED"


def _aggregate(states):
    states = set(states)
    for state in ("FAILED", "PENDING", "UNKNOWN", "PASS", "EXCLUDED"):
        if state in states:
            return state
    return "UNKNOWN"


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[a-fA-F0-9]{64}", value) is not None


def _traceable(evidence):
    """Check metadata presence only, without reading a source or signing it off."""
    if not isinstance(evidence, list) or not all(isinstance(x, dict) for x in evidence):
        raise ValueError("evidence must be an array of objects")
    for record in evidence:
        path = record.get("instance_path")
        if not (_text(path) or (isinstance(path, list) and path and all(map(_text, path)))):
            return False
        if not _digest(record.get("source_sha256")):
            return False
        if not all(_text(record.get(k)) for k in ("handle", "rule_version", "reviewer_disposition")):
            return False
        if not isinstance(record.get("transform_chain"), list) or record.get("raw_value") in (None, [], {}):
            return False
        if isinstance(record["raw_value"], str) and not _text(record["raw_value"]):
            return False
    return bool(evidence)


def _spans(raw, name):
    if raw is None:
        return None
    if not isinstance(raw, list):
        raise ValueError(f"{name} must be an array of intervals")
    result = []
    for pair in raw:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"{name} requires [low, high] intervals")
        low, high = (_number(v, name) for v in pair)
        if low >= high:
            raise ValueError(f"{name} requires low < high")
        result.append((low, high))
    return result


def _sweep(expected, observed):
    """Split at every boundary. Count active intervals per source independently."""
    events = Counter()
    for i, spans in enumerate((expected, observed)):
        for low, high in spans:
            events[(low, i)] += 1
            events[(high, i)] -= 1
    points = sorted({z for z, _ in events})
    result = {"gaps": [], "outside": [], "overlaps": []}
    want = have = 0
    for a, b in zip(points, points[1:]):
        want += events[(a, 0)]
        have += events[(a, 1)]
        for key, active in (
            ("gaps", want and not have),
            ("outside", have and not want),
            ("overlaps", have > 1),
        ):
            if active:
                group = result[key]
                if group and group[-1][1] == a:
                    group[-1][1] = b
                else:
                    group.append([a, b])
    return result


def _facade(row, tolerance):
    if not _text(row.get("face")):
        raise ValueError("a facade record requires a face identifier")
    want = _spans(row.get("expected"), "expected")
    have = _spans(row.get("observed"), "observed")
    if want is None or have is None:
        return {"vertical": "UNKNOWN", "overlap": "UNKNOWN"}, {
            "gaps": None, "outside": None, "overlaps": None
        }
    difference = _sweep(want, have)

    def significant(field):
        return any(b - a > tolerance for a, b in difference[field])

    if not want and not have:
        coverage = "UNKNOWN"
    elif not want or not have or significant("gaps") or significant("outside"):
        coverage = "FAILED"
    else:
        coverage = "PASS"
    return {
        "vertical": coverage,
        "overlap": "FAILED" if significant("overlaps") else "PASS",
    }, difference


def _distance(row, key, tolerance):
    value = row.get(key)
    if value is None:
        return "UNKNOWN"
    return "PASS" if abs(_number(value, key)) <= tolerance else "FAILED"


def _wall(row, tolerance):
    return {
        "contact": _distance(row, "gap", tolerance),
        "native_join": _flag(row.get("native_join"), "native_join"),
    }, {}


def _route(row, tolerance):
    linked = _flag(row.get("linked"), "linked")
    compatible = _flag(row.get("compatible"), "compatible")
    datum = _flag(row.get("same_datum"), "same_datum")
    actual, target = row.get("actual_z"), row.get("target_z")
    for label, value in (("actual_z", actual), ("target_z", target)):
        if value is not None:
            _number(value, label)
    delta = None
    elevation = "UNKNOWN"
    if datum == "PASS" and actual is not None and target is not None:
        delta = _number(actual - target, "delta_z")
        elevation = "PASS" if abs(delta) <= tolerance else "FAILED"
    return {
        "connection": _aggregate([linked, compatible]),
        "support": _distance(row, "support_gap", tolerance),
        "elevation": elevation,
    }, {"delta_z": delta}


def _protected(row, _tolerance):
    before, after = row.get("before"), row.get("after")
    if not _digest(before):
        raise ValueError("protected.before requires a SHA-256 digest")
    if after is not None and not _digest(after):
        raise ValueError("protected.after must be a SHA-256 digest or null")
    same = after is not None and before.lower() == after.lower()
    return {"fingerprint": "PASS" if same else "FAILED"}, {"missing": after is None}


GROUPS = {
    "facades": _facade,
    "walls": _wall,
    "routes": _route,
    "protected": _protected,
}


def review(payload):
    """Return technical findings, preserving the source record on each result."""
    if not isinstance(payload, dict) or not _text(payload.get("units")):
        raise ValueError("units must name the shared length unit")
    tolerance = _number(payload.get("tolerance"), "tolerance")
    if tolerance < 0:
        raise ValueError("tolerance cannot be negative")
    groups, summary = {}, {}
    for name, check in GROUPS.items():
        rows = payload.get(name, [])
        if not isinstance(rows, list):
            raise ValueError(f"{name} must be an array")
        results, seen = [], set()
        for index, row in enumerate(rows):
            location = f"{name}[{index}]"
            if not isinstance(row, dict) or not _text(row.get("id")):
                raise ValueError(f"{location} requires an id")
            key = row["id"]
            if key in seen:
                raise ValueError(f"duplicate id in {name}: {key}")
            seen.add(key)
            state = row.get("state")
            if state is not None and state not in ("PENDING", "UNKNOWN", "EXCLUDED", "FAILED"):
                raise ValueError(f"{location} invalid state, PASS must be measured")
            if state and name == "protected":
                raise ValueError("protected rows cannot skip comparison")
            try:
                evidence = copy.deepcopy(row.get("evidence", []))
                evidence_status = "PASS" if _traceable(evidence) else "UNKNOWN"
                checks, extra = ({}, {}) if state else check(row, tolerance)
            except ValueError as exc:
                raise ValueError(f"{location} {exc}") from exc
            result = {
                "id": key,
                "status": state or _aggregate(checks.values()),
                "checks": checks,
                "evidence": evidence,
                "evidence_status": evidence_status,
                "input": copy.deepcopy({k: v for k, v in row.items() if k != "evidence"}),
                **extra,
            }
            if name == "facades":
                result["face"] = row.get("face")
            results.append(result)
        groups[name] = results
        counts = Counter(x["status"] for x in results)
        summary[name] = {"total": len(results), **{k: counts[k] for k in STATES}}
    all_rows = [row for records in groups.values() for row in records]
    return {
        "rule_version": RULE_VERSION,
        "units": payload["units"],
        "tolerance": tolerance,
        "status": _aggregate(row["status"] for row in all_rows),
        "evidence_status": _aggregate(row["evidence_status"] for row in all_rows),
        "engineering_acceptance": False,
        "summary": summary,
        "groups": groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Normalized UTF-8 JSON records")
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8-sig"))
        result = review(payload)
        print(json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 1 if result["status"] == "FAILED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
