"""Live local relay/OCR test with SYNTHETIC screenshots, no phone device claim."""
import json
import argparse
import os
from pathlib import Path
import time
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from smoke_model import screenshot

BASE = "http://127.0.0.1:8783"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default=BASE)
    args = parser.parse_args()
    parsed = urlsplit(args.base)
    if (parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in ('', '/') or not parsed.hostname
            or (parsed.scheme != 'https' and not (parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'))):
        raise ValueError('Use HTTPS, or the loopback development relay.')
    base = args.base.rstrip('/')
    tokens = {role: os.environ["IPHONE_" + role.upper() + "_TOKEN"] for role in ("source", "bridge")}

    def api(path, role, body=None):
        req = Request(base + path, headers={"Authorization": "Bearer " + tokens[role], "Content-Type": "application/json"},
                      data=None if body is None else json.dumps(body).encode())
        with urlopen(req, timeout=15) as response:
            return json.load(response)

    report = {"scope": "live relay HTTP and OCR on synthetic fixtures; no iPhone/BLE/network-distance validation", "transport": parsed.scheme, "results": []}
    api("/goal", "bridge", {"goal": "카카오톡 프로필 사진 변경"})
    for index, (title, buttons, expected) in enumerate([
        ("카카오톡 내 프로필", ["프로필 편집", "나와의 채팅"], "move"),
        ("사진 선택", ["최근 항목", "앨범"], "wait"),
    ]):
        frame = int(time.time() * 1000)
        started = time.monotonic()
        api("/frame", "source", {"frame_id": frame, "goal": "카카오톡 프로필 사진 변경", "image": screenshot(title, buttons)})
        command = {}
        while time.monotonic() - started < 12:
            command = api("/command", "bridge")
            if command.get("frame_id") == frame and command.get("action") == expected:
                break
            time.sleep(0.2)
        passed = command.get("frame_id") == frame and command.get("action") == expected
        if passed:
            passed = api("/ack", "bridge", {"command_id": command["command_id"]}).get("accepted") is True
        report["results"].append({"fixture": index, "expected": expected, "actual": command.get("action"),
                                  "passed": passed, "seconds": round(time.monotonic() - started, 3)})
    api("/stop", "bridge", {})
    status = api("/status", "bridge")
    report["results"].append({"case": "stop", "passed": status.get("active") is False})
    # Leave a fresh, empty guidance session for the eventual device test.
    api("/goal", "bridge", {"goal": "카카오톡 프로필 사진 변경"})
    Path(__file__).with_name("build").joinpath("iphone-live-smoke-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if all(case["passed"] for case in report["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
