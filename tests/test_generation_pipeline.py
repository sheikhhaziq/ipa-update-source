
"""Integration tests for the source generation pipeline."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_source
from scripts.ipa_verifier import IPAVerificationError


class GenerationPipelineTests(unittest.TestCase):

    def test_failed_ipa_verification_preserves_existing_source(self):
        """A failed IPA verification must not overwrite repo.json."""

        registry = {
            "apps": [
                {
                    "id": "ytkace",
                    "name": "YTKACE",
                    "repository": "itzzace/ytkace",
                    "enabled": True,
                }
            ]
        }

        release = {
            "tag_name": "v1.1.9",
        }

        selected_release = {
            "version": "1.1.9",
            "assetName": "YTKACE_1.1.9_YouTube_21.47.6.ipa",
        }

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "repo.json"
            original_content = '{"name": "Last known good source"}\n'
            output_path.write_text(
                original_content,
                encoding="utf-8",
            )

            with (
                patch.object(
                    generate_source,
                    "OUTPUT_PATH",
                    output_path,
                ),
                patch.object(
                    generate_source,
                    "load_registry",
                    return_value=registry,
                ),
                patch.object(
                    generate_source,
                    "get_latest_release",
                    return_value=release,
                ),
                patch.object(
                    generate_source,
                    "select_release",
                    return_value=selected_release,
                ),
                patch.object(
                    generate_source,
                    "verify_ipa",
                    side_effect=IPAVerificationError(
                        "Bundle identifier mismatch"
                    ),
                ) as verify_mock,
                patch.object(
                    generate_source,
                    "build_source",
                ) as build_mock,
            ):
                with self.assertRaises(IPAVerificationError):
                    generate_source.main()

                verify_mock.assert_called_once()
                build_mock.assert_not_called()

            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                original_content,
            )


if __name__ == "__main__":
    unittest.main()
