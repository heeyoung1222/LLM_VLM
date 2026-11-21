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
(cd build/package && /usr/bin/zip -qr ../PhoneGuideCapture-unsigned.ipa Payload)
echo 'Unsigned IPA built. Signing, installation, and device validation remain required.'
