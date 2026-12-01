
"""Tests for IPA download and metadata verification."""

import io
import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts.ipa_verifier import (
    IPAVerificationError,
    verify_ipa,
)


APP_CONFIG = {
    "expected_bundle_identifier": "com.google.ios.youtube",
    "expected_minimum_ios_version": "17.0",
}

INFO_PLIST = {
    "CFBundleIdentifier": "com.google.ios.youtube",
    "CFBundleShortVersionString": "21.47.6",
    "CFBundleVersion": "21.47.6",
    "MinimumOSVersion": "17.0",
}


def make_ipa(info=None):
    """Create a minimal synthetic IPA archive."""

    info = info or INFO_PLIST
    output = io.BytesIO()

    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(
            "Payload/YouTube.app/Info.plist",
            plistlib.dumps(info),
        )

    return output.getvalue()


class IPAVerifierTests(unittest.TestCase):

    def setUp(self):
        self.ipa_data = make_ipa()

        self.release_result = {
            "downloadURL": "https://example.com/app.ipa",
            "size": len(self.ipa_data),
        }

    def mock_download(self, url, destination, expected_size):
        """Write the synthetic IPA instead of downloading it."""

        Path(destination).write_bytes(self.ipa_data)

    @patch(
        "scripts.ipa_verifier._download_ipa"
    )
    def test_verifies_valid_ipa(self, download):
        download.side_effect = self.mock_download

        result = verify_ipa(
            self.release_result,
            APP_CONFIG,
        )

        self.assertEqual(
            result["bundle_identifier"],
            "com.google.ios.youtube",
        )
        self.assertEqual(result["app_version"], "21.47.6")
        self.assertEqual(result["build_version"], "21.47.6")
        self.assertEqual(result["minimum_ios_version"], "17.0")

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_wrong_bundle_identifier(self, download):
        info = dict(INFO_PLIST)
        info["CFBundleIdentifier"] = "com.example.wrong"
        self.ipa_data = make_ipa(info)
        self.release_result["size"] = len(self.ipa_data)
        download.side_effect = self.mock_download

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, APP_CONFIG)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_wrong_minimum_ios_version(self, download):
        info = dict(INFO_PLIST)
        info["MinimumOSVersion"] = "16.0"
        self.ipa_data = make_ipa(info)
        self.release_result["size"] = len(self.ipa_data)
        download.side_effect = self.mock_download

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, APP_CONFIG)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_missing_app_version(self, download):
        info = dict(INFO_PLIST)
        del info["CFBundleShortVersionString"]
        self.ipa_data = make_ipa(info)
        self.release_result["size"] = len(self.ipa_data)
        download.side_effect = self.mock_download

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, APP_CONFIG)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_missing_minimum_ios_version(self, download):
        info = dict(INFO_PLIST)
        del info["MinimumOSVersion"]
        self.ipa_data = make_ipa(info)
        self.release_result["size"] = len(self.ipa_data)
        download.side_effect = self.mock_download

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, APP_CONFIG)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_checks_expected_app_version_when_configured(self, download):
        download.side_effect = self.mock_download

        config = {
            **APP_CONFIG,
            "expected_app_version": "21.47.7",
        }

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, config)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_missing_expected_minimum_ios(self, download):
        download.side_effect = self.mock_download

        config = {
            "expected_bundle_identifier": "com.google.ios.youtube",
        }

        with self.assertRaises(IPAVerificationError):
            verify_ipa(self.release_result, config)

    @patch("scripts.ipa_verifier._download_ipa")
    def test_rejects_invalid_download_size(self, download):
        download.side_effect = self.mock_download

        release = {
            **self.release_result,
            "size": -1,
        }

        with self.assertRaises(IPAVerificationError):
            verify_ipa(release, APP_CONFIG)


if __name__ == "__main__":
    unittest.main()
