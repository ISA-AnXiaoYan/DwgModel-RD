"""Build the published file:// viewer from the modelling team's frozen web readback."""
import argparse
import base64
import gzip
import json
import shutil
from pathlib import Path


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def index(source, file):
    raw = (source / "data" / file).read_text(encoding="utf-8")
    return json.loads(raw.partition(" = ")[2].strip().rstrip(";"))


def write_index(target, name, records):
    (target / "data" / (name + ".js")).write_text(
        "window.L05" + name.capitalize() + " = " +
        json.dumps(records, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")


def pack(path, kind, value):
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    data = base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode("ascii")
    path.write_text(f'document.currentScript.ready = window.L05Portable.unpack("{kind}","{data}");\n',
                    encoding="ascii")


def publish_model(source, target, record):
    text = (source / record["script"]).read_text(encoding="utf-8")
    model = json.loads(text.splitlines()[1].partition(" = ")[2].rstrip(";"))
    assert model["sha256"] == record["sha256"] and model["runId"] == record["runId"]
    record["script"] = "data/" + record["runId"] + "-model.js"
    pack(target / record["script"], "model", model)
    return len(model["objects"])


def copy_evidence_file(source, target, relative):
    path = (source / relative).resolve()
    if not path.is_relative_to((source / "data").resolve()):
        raise ValueError(relative)
    if path.suffix not in {".svg", ".pdf", ".png", ".html", ".json"}:
        raise ValueError("Unsupported evidence " + relative)
    dest = target / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, dest)


def publish_evidence(source, target, record, printed_sheets):
    text = (source / record["evidenceScript"]).read_text(encoding="utf-8")
    evidence = json.loads(text.partition("})(")[2].strip()[:-2])
    assert evidence["discipline"] == record["discipline"] and evidence["runId"] == record["runId"]
    pictures = {}
    files = set()
    for item in evidence.get("sources", []):
        item.pop("sourceDocument", None)  # Keep the extracted table cells and their identity.
        if item.get("evidence"):
            files.add(item["evidence"])
        for asset in (item.get("assets") or {}).values():
            for field in ("image", "pdf"):
                path = asset.get(field)
                if path:
                    files.add(path)
    for path in sorted(files):
        if path.startswith("data/linework/") and path.endswith(".svg"):
            local = (source / path).resolve()
            if not local.is_relative_to((source / "data/linework").resolve()):
                raise ValueError(path)
            pictures[path] = local.read_text(encoding="utf-8")
        elif path.startswith("data/source-documents/") and path.endswith(".svg"):
            local = (source / path).resolve()
            if not local.is_relative_to((source / "data/source-documents").resolve()):
                raise ValueError(path)
            if path not in printed_sheets:
                printed_sheets[path] = local.read_text(encoding="utf-8")
        else:
            copy_evidence_file(source, target, path)
    record["evidenceScript"] = "data/" + record["runId"] + "-evidence.js"
    pack(target / record["evidenceScript"], "evidence", {"evidence":evidence, "pictures":pictures})
    return len(evidence.get("sources", [])), len(pictures)


def build(source, target, architecture):
    (target / "data").mkdir(parents=True, exist_ok=True)
    formal = index(source, "catalog.js")
    sealed = index(source, "sealed-catalog.js")
    admissions = index(source, "admissions.js")
    current = index(source, "current.js")
    selected = ["L05-F0", "L05-I1", "L05-A0", "L05-A1", architecture]
    catalog, sealed_catalog, report = [], [], []
    printed_sheets = {}
    for run in selected:
        original = next(r for r in sealed if r["runId"] == run)
        contract = next((r for r in formal if r["runId"] == run and r["sha256"] == original["sha256"]), None)
        if contract:
            record = dict(contract)
            for key in ("sealSha256", "producerReadbackPassed", "humanAcceptance"):
                record[key] = original.get(key)
            if original.get("producerReadbackPassed") is False:
                record["reason"] = original.get("reason")
        else:
            record = dict(original)
        record["firstGeometry"] = run == current[record["discipline"]].get("firstGeometry")
        objects = publish_model(source, target, record) if record.get("script") else 0
        sources, linework = publish_evidence(source, target, record, printed_sheets)
        check = next((a for a in admissions if a["runId"] == run and a["sha256"] == original["sha256"]), {})
        report.append({"runId":run, "modelSha256":record.get("sha256"), "objects":objects,
                       "sourceReferences":sources, "lineworkCropsAndFrames":linework,
                       "producerReadbackPassed":record.get("producerReadbackPassed"),
                       "contractStatus":check.get("status"), "errors":check.get("errorCount"),
                       "warnings":check.get("warningCount"), "humanAcceptance":record.get("humanAcceptance")})
        for key in ("receipt", "readback", "nativeReadback", "contract", "model", "resultEvidence"):
            record.pop(key, None)
        (catalog if contract else sealed_catalog).append(record)
    published_checks = []
    for check in admissions:
        if check["runId"] not in selected:
            continue
        check.pop("report", None)
        if check.get("previousComparison"):
            check["previousComparison"].pop("report", None)
        published_checks.append(check)
    write_index(target, "catalog", catalog)
    write_index(target, "sealed", sealed_catalog)
    write_index(target, "admissions", published_checks)
    pack(target / "data/printed-sheets.js", "drawings", printed_sheets)
    write_json(target / "versions.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--architecture", default="L05-A10")
    args = parser.parse_args()
    build(args.source.resolve(), Path(__file__).resolve().parents[1], args.architecture)
