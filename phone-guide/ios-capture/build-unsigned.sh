#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -f Private.xcconfig ]; then
  echo 'Missing Private.xcconfig; configure privately before building.' >&2
  exit 1
fi
command -v xcodegen >/dev/null
command -v xcodebuild >/dev/null
xcodegen generate
xcodebuild -project PhoneGuideCapture.xcodeproj -scheme PhoneGuideCapture \
  -configuration Release -sdk iphoneos -derivedDataPath build \
  CODE_SIGNING_ALLOWED=NO build
mkdir -p build/package/Payload
ditto build/Build/Products/Release-iphoneos/PhoneGuideCapture.app \
  build/package/Payload/PhoneGuideCapture.app
# AltStore discovers requested groups from Mach-O entitlements, not this source
# plist. Embed ad-hoc entitlements for its subsequent Apple-account re-signing.
APP=build/package/Payload/PhoneGuideCapture.app
for TARGET in "$APP/PlugIns/PhoneGuideBroadcast.appex" "$APP"; do
  /usr/bin/codesign --force --sign - --timestamp=none \
    --entitlements SharedGroup.entitlements --generate-entitlement-der "$TARGET"
  python3 - "$TARGET" <<'PY'
import plistlib, subprocess, sys
target = sys.argv[1]
entitlements = plistlib.loads(subprocess.check_output(
    ['codesign', '-d', '--entitlements', ':-', target], stderr=subprocess.DEVNULL))
assert entitlements == {'com.apple.security.application-groups': ['group.org.phoneguide.capture']}
details = subprocess.check_output(['codesign', '-dv', target], stderr=subprocess.STDOUT).decode()
assert 'adhoc' in details and 'Authority=' not in details
from pathlib import Path
assert not (Path(target) / 'embedded.mobileprovision').exists()
print('Ad-hoc App Group entitlement input verified; not Apple signed.')
PY
done
# No Apple signature/provisioning is supplied. Omit resource seals so private
# connection configuration remains possible before AltStore signs the package.
(cd build/package && /usr/bin/zip -qr ../PhoneGuideCapture-unsigned.ipa Payload -x '*_CodeSignature*')
echo 'Unsigned IPA built. Signing, installation, and device validation remain required.'
