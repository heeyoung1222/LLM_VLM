"""Configure a capture IPA locally, before free-account signing.

Build-produced ad-hoc Mach-O entitlement markers may be present for AltStore.
Apple signing/provisioning is not supplied; resource-signature inputs are rejected.

No Apple credentials are accepted. Private relay credentials never need to enter
the cloud build job. This does not sign, install, or prove ReplayKit works.
"""
import argparse
import getpass
import os
from pathlib import Path
import plistlib
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

PLIST = "Payload/PhoneGuideCapture.app/PlugIns/PhoneGuideBroadcast.appex/Info.plist"


def configure(source, destination, endpoint, token):
    parsed = urlsplit(endpoint)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.hostname.lower() == "your-https-host" or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path != "/frame"):
        raise ValueError("Expected an HTTPS /frame endpoint without credentials/query/fragment")
    if (not isinstance(token, str) or not 32 <= len(token) <= 256
            or token.startswith("REPLACE_") or "$(" in token
            or any(ord(c) < 33 or ord(c) > 126 for c in token)):
        raise ValueError("Expected a 32..256-character printable source token")
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or destination.exists():
        raise ValueError("Use a new output file, distinct from the input")
    with ZipFile(source) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if (len(names) != len(set(names)) or PLIST not in names
                or any("_CodeSignature/" in name for name in names)
                or any(info.file_size > 100_000_000 for info in infos)
                or sum(info.file_size for info in infos) > 300_000_000):
            raise ValueError("Expected a bounded, unsigned capture IPA with one extension plist")
        config = plistlib.loads(archive.read(PLIST))
        config["RelayFrameURL"], config["RelaySourceToken"] = endpoint, token
        config["CFBundleDisplayName"] = "Phone Guide Broadcast"
        replacement = plistlib.dumps(config, fmt=plistlib.FMT_BINARY)
        # Exclusive creation prevents accidental overwrite of a signed app or source.
        with destination.open("xb") as output:
            with ZipFile(output, "w", compression=ZIP_DEFLATED) as configured:
                for info in infos:
                    data = replacement if info.filename == PLIST else archive.read(info)
                    if info.filename == "Payload/PhoneGuideCapture.app/Info.plist":
                        parent = plistlib.loads(data)
                        parent["CFBundleDisplayName"] = "Phone Guide Capture"
                        data = plistlib.dumps(parent, fmt=plistlib.FMT_BINARY)
                    configured.writestr(info, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_ipa")
    parser.add_argument("output_ipa")
    parser.add_argument("--endpoint", required=True)
    args = parser.parse_args()
    token = os.environ.get("IPHONE_SOURCE_TOKEN") or getpass.getpass("Source relay token (hidden): ")
    configure(args.input_ipa, args.output_ipa, args.endpoint, token)
    print("Configured unsigned IPA saved locally. Signing and device validation still required.")


if __name__ == "__main__":
    main()
