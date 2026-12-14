"""Real local OCR/VLM on SYNTHETIC fixtures; never claims Kakao device accuracy."""
import json
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen
from ios_guidance import analyze_ios
from smoke_model import screenshot

CASES = [
    ("profile-edit", "카카오톡 내 프로필", ["프로필 편집", "나와의 채팅"], "normal", "", "point"),
    ("choose-photo", "사진 선택", ["최근 항목", "앨범"], "normal", "", "wait"),
    ("duplicate", "카카오톡 내 프로필", ["프로필 편집", "프로필 편집"], "normal", "", "unclear"),
    ("blur", "카카오톡 내 프로필", ["프로필 편집"], "blur", "", "unclear"),
    ("crop", "카카오톡 내 프로필", ["프로필 편집"], "crop", "", "unclear"),
    ("wait-no-exit", "사진 선택", ["최근 항목", "앨범"], "normal", "wait:photo", "wait"),
]


def main():
    report = {"fixtures": "synthetic; not actual iPhone/Kakao screenshots", "results": []}
    try:
        with urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
            report["available_models"] = [row.get("name") for row in json.load(response).get("models", [])]
    except Exception as error:
        report.update(status="blocked", reason=type(error).__name__,
                      detail="Local model readiness check failed; no quality cases executed.")
    else:
        for name, title, buttons, variant, previous, expected in CASES:
            started = perf_counter()
            try:
                actual = analyze_ios("카카오톡 프로필 사진 변경", previous, screenshot(title, buttons, variant))
            except Exception as error:
                actual = {"mode": "error", "error": type(error).__name__}
            report["results"].append({"name": name, "expected": expected, "actual": actual,
                                      "passed": actual.get("mode") == expected,
                                      "seconds": round(perf_counter() - started, 3)})
        report["status"] = "completed"
    Path(__file__).with_name("ios-smoke-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["status"] == "completed" and all(row["passed"] for row in report["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
