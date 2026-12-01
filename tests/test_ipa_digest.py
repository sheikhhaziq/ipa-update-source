
"""Tests for GitHub release asset SHA-256 verification."""

import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.ipa_verifier import (
    IPAVerificationError,
    _download_ipa,
)


class IPADigestTests(unittest.TestCase):

    def test_accepts_matching_sha256_digest(self):
        content = b"test ipa content"
        digest = "sha256:" + hashlib.sha256(content).hexdigest()

        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "app.ipa"

            with patch(
                "scripts.ipa_verifier.urllib.request.urlopen",
                return_value=io.BytesIO(content),
            ):
                _download_ipa(
                    "https://example.com/app.ipa",
                    destination,
                    len(content),
                    digest,
                )

            self.assertEqual(destination.read_bytes(), content)

    def test_rejects_mismatched_sha256_digest(self):
        content = b"test ipa content"
        wrong_digest = "sha256:" + ("0" * 64)

        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "app.ipa"

            with patch(
                "scripts.ipa_verifier.urllib.request.urlopen",
                return_value=io.BytesIO(content),
            ):
                with self.assertRaises(IPAVerificationError):
                    _download_ipa(
                        "https://example.com/app.ipa",
                        destination,
                        len(content),
                        wrong_digest,
                    )

    def test_rejects_invalid_digest_format(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "app.ipa"

            with self.assertRaises(IPAVerificationError):
                _download_ipa(
                    "https://example.com/app.ipa",
                    destination,
                    10,
                    "md5:invalid",
                )


if __name__ == "__main__":
    unittest.main()
