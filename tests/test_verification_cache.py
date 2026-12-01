
"""Tests for persistent IPA verification caching."""

import tempfile
import unittest
from pathlib import Path

from scripts.verification_cache import (
    empty_cache,
    get_verified_metadata,
    load_cache,
    record_verified_metadata,
    write_cache_atomically,
)


APP_CONFIG = {
    "id": "ytkace",
    "repository": "itzzace/ytkace",
    "expected_bundle_identifier": "com.google.ios.youtube",
    "expected_minimum_ios_version": "17.0",
}

RELEASE_RESULT = {
    "asset_id": 12345,
    "digest": "sha256:" + ("a" * 64),
    "size": 143414110,
    "downloadURL": (
        "https://github.com/itzzace/ytkace/releases/download/"
        "v1.1.9/YTKACE_1.1.9_YouTube_21.47.6.ipa"
    ),
}

METADATA = {
    "bundle_identifier": "com.google.ios.youtube",
    "app_version": "21.47.6",
    "build_version": "21.47.6",
    "minimum_ios_version": "17.0",
}


class VerificationCacheTests(unittest.TestCase):

    def test_reuses_metadata_for_exact_same_asset(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        self.assertEqual(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                RELEASE_RESULT,
            ),
            METADATA,
        )

    def test_does_not_reuse_when_asset_id_changes(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        changed = {
            **RELEASE_RESULT,
            "asset_id": 12346,
        }

        self.assertIsNone(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                changed,
            )
        )

    def test_does_not_reuse_when_digest_changes(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        changed = {
            **RELEASE_RESULT,
            "digest": "sha256:" + ("b" * 64),
        }

        self.assertIsNone(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                changed,
            )
        )

    def test_does_not_reuse_when_size_changes(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        changed = {
            **RELEASE_RESULT,
            "size": 123,
        }

        self.assertIsNone(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                changed,
            )
        )

    def test_does_not_reuse_when_download_url_changes(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        changed = {
            **RELEASE_RESULT,
            "downloadURL": "https://example.com/replacement.ipa",
        }

        self.assertIsNone(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                changed,
            )
        )

    def test_does_not_reuse_when_expected_metadata_changes(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        changed_config = {
            **APP_CONFIG,
            "expected_minimum_ios_version": "18.0",
        }

        self.assertIsNone(
            get_verified_metadata(
                cache,
                changed_config,
                RELEASE_RESULT,
            )
        )

    def test_does_not_cache_without_asset_digest(self):
        cache = empty_cache()

        result_without_digest = {
            **RELEASE_RESULT,
            "digest": None,
        }

        record_verified_metadata(
            cache,
            APP_CONFIG,
            result_without_digest,
            METADATA,
        )

        self.assertIsNone(
            get_verified_metadata(
                cache,
                APP_CONFIG,
                result_without_digest,
            )
        )

    def test_loads_and_saves_cache(self):
        cache = empty_cache()

        record_verified_metadata(
            cache,
            APP_CONFIG,
            RELEASE_RESULT,
            METADATA,
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "verified-assets.json"

            write_cache_atomically(path, cache)
            loaded = load_cache(path)

        self.assertEqual(
            get_verified_metadata(
                loaded,
                APP_CONFIG,
                RELEASE_RESULT,
            ),
            METADATA,
        )

    def test_missing_cache_returns_empty_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            cache = load_cache(path)

        self.assertEqual(cache, empty_cache())

    def test_corrupt_cache_returns_empty_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "verified-assets.json"
            path.write_text("{invalid json", encoding="utf-8")

            cache = load_cache(path)

        self.assertEqual(cache, empty_cache())


if __name__ == "__main__":
    unittest.main()
