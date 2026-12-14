"""Read-only inspection of native build artifacts before device signing."""
import argparse
import hashlib
import json
from pathlib import Path
import plistlib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def inspect_ipa(path, capture=False):
    path = Path(path)
    with ZipFile(path) as archive:
        infos = archive.infolist()
        names = [item.filename for item in infos]
        if len(names) != len(set(names)) or sum(item.file_size for item in infos) > 300_000_000:
            raise ValueError("Invalid or oversized archive")
        parents = [name for name in names if name.endswith(".app/Info.plist") and name.count("/") == 2]
        if len(parents) != 1:
            raise ValueError("Expected exactly one app")
        parent_path = parents[0]
        parent = plistlib.loads(archive.read(parent_path))
        executable = parent_path.removesuffix("Info.plist") + parent["CFBundleExecutable"]
        if archive.read(executable)[:4] not in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe"):
            raise ValueError("Missing native Mach-O executable")
        result = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                  "bundle_id": parent["CFBundleIdentifier"], "minimum_ios": parent.get("MinimumOSVersion"),
                  "version": parent["CFBundleShortVersionString"], "build": parent["CFBundleVersion"],
                  "code_signature_present": any("/_CodeSignature/" in name for name in names),
                  "device_installation": "not_verified"}
        if capture:
            extensions = [name for name in names if name.endswith(".appex/Info.plist")]
            if len(extensions) != 1:
                raise ValueError("Expected broadcast upload extension")
            extension = plistlib.loads(archive.read(extensions[0]))
            if extension.get("NSExtension", {}).get("NSExtensionPointIdentifier") != "com.apple.broadcast-services-upload":
                raise ValueError("Wrong extension type")
            if any(parent[key] != extension[key] for key in ("CFBundleShortVersionString", "CFBundleVersion")):
                raise ValueError("App and extension versions differ")
            # Deliberately never include the URL or token in the report.
            endpoint, token = extension.get("RelayFrameURL", ""), extension.get("RelaySourceToken", "")
            result["connection_configuration"] = "example_requires_private_setup" if (
                "YOUR-HTTPS-HOST" in endpoint or token.startswith("REPLACE_") or "$(" in token
            ) else "present_not_connectivity_verified"
            result["broadcast_extension"] = "present_version_matches"
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ipa-dir", type=Path, default=ROOT / "build" / "ios-run-44915793539")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "iphone-preflight-results.json")
    args = parser.parse_args()
    report = {"scope": "unsigned package inspection only; no signing, installation or device test", "artifacts": [], "errors": []}
    for name, capture in (("PhoneGuideCapture-unsigned.ipa", True), ("PhoneGuideBridge-unsigned.ipa", False)):
        try:
            report["artifacts"].append(inspect_ipa(args.ipa_dir / name, capture))
        except Exception as error:
            report["errors"].append({"file": name, "error": str(error)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return bool(report["errors"])


if __name__ == "__main__":
    raise SystemExit(main())
