import plistlib
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from configure_capture_ipa import PLIST, configure


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = Path(self.temp.name) / "input.ipa"
        self.output = Path(self.temp.name) / "output.ipa"
        with ZipFile(self.source, "w") as archive:
            archive.writestr(PLIST, plistlib.dumps({"CFBundleIdentifier": "test.capture.broadcast", "CFBundleDisplayName": "화면 공유"}))
            archive.writestr("Payload/PhoneGuideCapture.app/Info.plist", plistlib.dumps({"CFBundleDisplayName": "화면 도우미"}))
            archive.writestr("Payload/PhoneGuideCapture.app/executable", b"unchanged")

    def test_configure_unsigned_before_signing(self):
        configure(self.source, self.output, "https://example.test/frame", "s" * 32)
        with ZipFile(self.output) as archive:
            self.assertEqual(plistlib.loads(archive.read(PLIST))["RelaySourceToken"], "s" * 32)
            self.assertEqual(archive.read("Payload/PhoneGuideCapture.app/executable"), b"unchanged")
        with ZipFile(self.source) as archive:
            self.assertNotIn("RelaySourceToken", plistlib.loads(archive.read(PLIST)))

    def test_reject_insecure_or_credential_urls(self):
        for url in ("http://example.test/frame", "https://u:p@example.test/frame", "https://example.test/frame?secret=x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                configure(self.source, self.output, url, "s" * 32)

    def test_reject_signed_archive(self):
        with ZipFile(self.source, "a") as archive:
            archive.writestr("Payload/PhoneGuideCapture.app/_CodeSignature/CodeResources", b"signed")
        with self.assertRaises(ValueError):
            configure(self.source, self.output, "https://example.test/frame", "s" * 32)

    def test_no_overwrite(self):
        with self.assertRaises(ValueError):
            configure(self.source, self.source, "https://example.test/frame", "s" * 32)

    def test_reject_example_connection_credentials(self):
        with self.assertRaises(ValueError):
            configure(self.source, self.output, "https://YOUR-HTTPS-HOST/frame", "s" * 32)
        with self.assertRaises(ValueError):
            configure(self.source, self.output, "https://example.test/frame", "REPLACE_WITH_AT_LEAST_32_RANDOM_CHARACTERS")

    def test_ascii_registration_names_for_app_and_extension(self):
        configure(self.source, self.output, "https://example.test/frame", "s" * 32)
        with ZipFile(self.output) as archive:
            parent = plistlib.loads(archive.read("Payload/PhoneGuideCapture.app/Info.plist"))
            child = plistlib.loads(archive.read(PLIST))
            self.assertEqual(parent["CFBundleDisplayName"], "Phone Guide Capture")
            self.assertEqual(child["CFBundleDisplayName"], "Phone Guide Broadcast")
            self.assertEqual(child["CFBundleIdentifier"], "test.capture.broadcast")


if __name__ == "__main__":
    unittest.main()
