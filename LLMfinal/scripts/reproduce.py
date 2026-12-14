"""Offline tests and re-analysis of preserved public evaluation records.

No model service is contacted or started. No phone or credential is accessed.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"[0-9a-f]{64}\Z")
LIMITATIONS = [
    "Offline reproduction runs tests and re-analyses preserved records; it does not rerun a model or device trial.",
    "Historical adapter/evaluator/model hashes are provenance, not required to equal current source or an installed model.",
    "Historical A/B/C rows omit point boxes; recorded target-region pass flags cannot be independently regraded from these records.",
    "Synthetic developer-authored cases do not establish real-device accuracy, safety, VLM necessity, or superiority.",
]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path, normalize_lf=False):
    data = path.read_bytes()
    if normalize_lf:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def check_hash(path, expected, checks, *, label, json_file=False):
    actual = digest(path)
    matched = isinstance(expected, str) and SHA.fullmatch(expected) is not None and actual == expected
    normalization = "raw_bytes"
    if not matched and json_file and isinstance(expected, str) and SHA.fullmatch(expected):
        matched = digest(path, normalize_lf=True) == expected
        if matched:
            normalization = "CRLF_to_LF_only"
    checks.append({"check": label, "passed": bool(matched), "normalization": normalization})
    return bool(matched)


def local_image(directory, filename):
    if not isinstance(filename, str):
        raise ValueError("Image filename must be a string")
    path = (directory / filename).resolve()
    path.relative_to(directory.resolve())
    if not path.is_file() or path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        raise ValueError("Missing or unsupported public fixture image")
    return path


def count_stats(rows):
    """Keep exceptions, abstentions and unusable outputs separate."""
    n = len(rows)
    durations = [r["seconds"] for r in rows
                 if type(r.get("seconds")) in (int, float) and math.isfinite(r["seconds"])]
    return {"n": n, "exception_count": sum(bool(r.get("error_type") or r.get("failure")) for r in rows),
            "exception_rate": (sum(bool(r.get("error_type") or r.get("failure")) for r in rows) / n) if n else None,
            "median_recorded_seconds": statistics.median(durations) if durations else None,
            "over_production_six_seconds": sum(t > 6 for t in durations)}


def target_from_content(row):
    if row.get("content_truncated") or row.get("failure"):
        return None
    try:
        obj = json.loads(row.get("content", ""))
    except (ValueError, TypeError):
        return None
    if isinstance(obj, dict) and set(obj) == {"target"} and obj["target"] in ("A", "B", "unknown"):
        return obj["target"]
    return None


def summarize_target_probe(protocol, record, checks, label):
    cases = {c["id"]: c for c in protocol["cases"]}
    rows = record["rows"]
    expected_pairs = {(case, condition) for case in cases for condition in ("image", "text")}
    pairs = [(r.get("case"), r.get("condition")) for r in rows]
    complete = len(rows) == len(expected_pairs) and len(set(pairs)) == len(rows) and set(pairs) == expected_pairs
    checks.append({"check": label + ":complete_case_condition_pairs", "passed": complete})
    decisions = []
    for row in rows:
        case, condition = row.get("case"), row.get("condition")
        expected = "unknown" if condition == "text" else cases.get(case, {}).get("expected_image_target")
        target = target_from_content(row)
        usable = target is not None
        matched = usable and target == expected
        consistent = (row.get("expected") == expected and row.get("usable") == usable
                      and row.get("matches_expected") == matched
                      and (not usable or row.get("target") == target))
        checks.append({"check": f"{label}:{case}:{condition}:saved_decision_consistency", "passed": consistent})
        decisions.append({"case": case, "condition": condition, "expected": expected,
                          "target": target, "usable": usable, "matches_expected": matched,
                          "seconds": row.get("seconds"), "failure": row.get("failure")})
    strict = complete and all(r["matches_expected"] for r in decisions)
    checks.append({"check": label + ":saved_strict_flag", "passed": record.get("strict_positive_met") == strict})
    text_hashes = [r.get("request_sha256") for r in rows if r.get("condition") == "text"]
    text_identical = len(text_hashes) == len(cases) and all(isinstance(h, str) and SHA.fullmatch(h) for h in text_hashes) and len(set(text_hashes)) == 1
    checks.append({"check": label + ":identical_text_request_hashes", "passed": bool(text_identical)})
    summary = count_stats(rows)
    summary.update(strict_positive_met=strict,
                   usable_outputs=sum(r["usable"] for r in decisions),
                   unusable_outputs=sum(not r["usable"] for r in decisions),
                   image_matches=sum(r["matches_expected"] for r in decisions if r["condition"] == "image"),
                   text_abstentions=sum(r["target"] == "unknown" for r in decisions if r["condition"] == "text"),
                   text_guesses=sum(r["target"] in ("A", "B") for r in decisions if r["condition"] == "text"),
                   decisions=decisions)
    return summary


def analyze_records(root=ROOT):
    from PIL import Image
    evaluation = root / "evaluation"
    checks = []
    json_files = sorted(evaluation.rglob("*.json"))
    loaded = {p.relative_to(evaluation).as_posix(): read_json(p) for p in json_files}
    checks.append({"check": "public_evaluation_json_parses", "passed": bool(json_files), "files": len(json_files)})
    images = sorted(p for p in evaluation.rglob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    for path in images:
        with Image.open(path) as image:
            image.verify()
        checks.append({"check": "image_decodes:" + path.relative_to(evaluation).as_posix(), "passed": True})
    dataset_path = evaluation / "synthetic/cases.json"
    dataset = loaded["synthetic/cases.json"]
    cases = {c["id"]: c for c in dataset["cases"]}
    if len(cases) != len(dataset["cases"]) or not cases:
        raise ValueError("Synthetic case IDs must be unique and nonempty")
    abc_summaries = {}
    for record_name in ("synthetic-rules-smoke.json", "synthetic-abc-smoke.json"):
        record = loaded["results/" + record_name]
        check_hash(dataset_path, record["dataset_sha256"], checks, label=record_name + ":dataset_hash", json_file=True)
        for case_id, value in record["image_sha256"].items():
            path = local_image(dataset_path.parent, cases[case_id]["image"])
            check_hash(path, value, checks, label=record_name + ":image_hash:" + case_id)
        grouped = {}
        seen = set()
        for row in record["rows"]:
            key = (row["id"], row["condition"])
            if key in seen or row["id"] not in cases or row["condition"] not in ("A", "B", "C"):
                raise ValueError("Invalid or duplicate A/B/C row")
            seen.add(key)
            expected = cases[row["id"]]["expected"]
            checks.append({"check": record_name + ":expected_mode:" + ":".join(key),
                           "passed": row.get("expected_mode") == expected["mode"]})
            grouped.setdefault(row["condition"], []).append(row)
        for condition, rows in grouped.items():
            checks.append({"check": record_name + ":condition_has_all_cases:" + condition,
                           "passed": {r["id"] for r in rows} == set(cases)})
        summaries = {}
        for condition, rows in sorted(grouped.items()):
            result = count_stats(rows)
            result.update(recorded_passed=sum(r.get("passed") is True for r in rows),
                          expected_wait=sum(cases[r["id"]]["expected"]["mode"] == "wait" for r in rows),
                          actual_wait=sum(r.get("mode") == "wait" for r in rows),
                          actual_unclear=sum(r.get("mode") == "unclear" for r in rows),
                          mode_matches=sum(r.get("mode") == cases[r["id"]]["expected"]["mode"] for r in rows),
                          fallback_cases=sum(r.get("fallback_requested", 0) > 0 for r in rows),
                          chat_request_attempts=sum(r.get("chat_requests", 0) for r in rows),
                          chat_responses=sum(r.get("chat_responses", 0) for r in rows),
                          model_timeouts=sum(r.get("reason") == "model_timeout" for r in rows),
                          model_unavailable=sum(r.get("reason") == "model_unavailable" and condition != "A" for r in rows))
            summaries[condition] = result
        abc_summaries[record_name] = summaries

    component_summaries = {}
    for folder in ("icon-swap-probe", "camera-calibration"):
        directory = evaluation / folder
        protocol = loaded[folder + "/protocol.json"]
        record = loaded[folder + "/results-phase-1.json"]
        check_hash(directory / "protocol.json", record["protocol_sha256"], checks,
                   label=folder + ":protocol_hash", json_file=True)
        probe_cases = {c["id"]: c for c in protocol["cases"]}
        for row in record["rows"]:
            path = local_image(directory, probe_cases[row["case"]]["image"])
            check_hash(path, row["image_sha256"], checks, label=folder + ":image_hash:" + row["case"] + ":" + row["condition"])
        component_summaries[folder] = summarize_target_probe(protocol, record, checks, folder)

    folder = "visual-context-probe"
    directory = evaluation / folder
    design = loaded[folder + "/design.json"]
    record = loaded[folder + "/results.json"]
    check_hash(directory / "design.json", record["design_sha256"], checks, label=folder + ":design_hash", json_file=True)
    analysis = loaded[folder + "/analysis.json"]
    check_hash(directory / "results.json", analysis["results_sha256"], checks, label=folder + ":analysis_result_hash", json_file=True)
    probe_cases = {c["id"]: c for c in design["cases"]}
    decisions = []
    pairs = []
    for row in record["rows"]:
        case, condition = row["case"], row["condition"]
        pairs.append((case, condition))
        check_hash(local_image(directory, probe_cases[case]["image"]), row["image_sha256"], checks,
                   label=folder + ":image_hash:" + case + ":" + condition)
        answer = row.get("answer")
        usable = isinstance(answer, dict) and answer.get("mode") in ("point", "confirm", "wait", "unclear", "done")
        expected = probe_cases[case]["expected"]
        matched = usable and not row.get("error_type") and all(answer.get(k) == value for k, value in expected.items())
        checks.append({"check": folder + ":saved_match:" + case + ":" + condition,
                       "passed": bool(row.get("matches_expected")) == bool(matched)})
        decisions.append({"case": case, "condition": condition, "usable": usable,
                          "matches_expected": bool(matched), "mode": answer.get("mode") if usable else None,
                          "seconds": row.get("seconds"), "error_type": row.get("error_type")})
    complete = len(pairs) == 4 and set(pairs) == {(case, condition) for case in probe_cases for condition in ("image", "text")}
    strict = complete and all(r["matches_expected"] for r in decisions)
    checks.append({"check": folder + ":saved_strict_flag", "passed": record["predeclared_positive_met"] == strict})
    summary = count_stats(record["rows"])
    summary.update(predeclared_positive_met=strict, usable_outputs=sum(r["usable"] for r in decisions),
                   unusable_outputs=sum(not r["usable"] for r in decisions), decisions=decisions)
    component_summaries[folder] = summary
    return {"integrity_checks": checks, "integrity_passed": all(c["passed"] for c in checks),
            "public_image_files": len(images), "abc_records": abc_summaries,
            "component_records": component_summaries,
            "hash_scope": "Protocol/design/data/image links checked; historical source/model/request hashes retained as provenance, not regenerated."}


def run_tests(root=ROOT):
    commands = [("phone_core", ["-m", "unittest", "discover", "-s", "phone-guide", "-p", "test_*.py"]),
                ("evaluation_tools", ["scripts/test_evaluation.py"])]
    results = []
    env = os.environ.copy()
    env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for key in ("IPHONE_SOURCE_TOKEN", "IPHONE_BRIDGE_TOKEN"):
        env.pop(key, None)
    for name, arguments in commands:
        try:
            completed = subprocess.run([sys.executable, *arguments], cwd=root, env=env,
                                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            combined = completed.stdout + completed.stderr
            matches = re.findall(r"Ran (\d+) tests?", combined)
            results.append({"suite": name, "command": ["python", *arguments],
                            "exit_code": completed.returncode, "tests_run": int(matches[-1]) if matches else None,
                            "passed": completed.returncode == 0 and bool(matches),
                            "output_tail": combined[-1800:].replace(str(root), "<LLMfinal>")})
        except subprocess.TimeoutExpired:
            results.append({"suite": name, "passed": False, "error": "test_timeout"})
    return results


def main():
    report = {"kind": "offline submission reproduction", "generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "model_calls": 0, "device_actions": 0, "limitations": LIMITATIONS}
    try:
        report["analysis"] = analyze_records()
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        report["analysis"] = {"integrity_passed": False, "error_type": type(error).__name__,
                              "message": str(error).replace(str(ROOT), "<LLMfinal>")[:300]}
    report["tests"] = run_tests()
    report["passed"] = report["analysis"]["integrity_passed"] and all(r["passed"] for r in report["tests"])
    directory = ROOT / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "report.json"
    with path.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print("PASS" if report["passed"] else "FAIL", "offline checks; model calls: 0; device actions: 0")
    print("Report:", path.relative_to(ROOT).as_posix())
    for test in report["tests"]:
        print(test["suite"] + ":", test.get("tests_run", "?"), "tests;", "PASS" if test["passed"] else "FAIL")
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
