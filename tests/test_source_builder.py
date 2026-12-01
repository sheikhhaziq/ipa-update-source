
"""Tests for AltSource generation and validation."""

import copy
import unittest

from scripts.source_generator import (
    SourceGenerationError,
    build_source,
)
from scripts.validate_source import (
    SourceValidationError,
    validate_source,
)


REGISTRY = {
    "schema_version": 1,
    "source": {
        "name": "IPA Update Source",
        "identifier": "com.sheikhhaziq.ipa-update-source",
        "website": "https://github.com/sheikhhaziq/ipa-update-source",
        "subtitle": "Updates for selected iOS apps",
        "description": "A community-maintained catalogue.",
    },
    "apps": [
        {
            "id": "ytkace",
            "name": "YTKACE",
            "enabled": True,
            "developer_name": "itzzace",
            "subtitle": "YTKACE for iOS",
            "localized_description": "YTKACE iOS app.",
            "expected_bundle_identifier": "com.google.ios.youtube",
        }
    ],
}


RELEASE = {
    "version": "1.1.9",
    "versionDate": "2026-11-22T23:14:00Z",
    "versionDescription": "Release notes",
    "downloadURL": "https://example.com/app.ipa",
    "size": 143414110,
}


def make_source():
    """Build a fresh test source."""

    return build_source(
        REGISTRY,
        {"ytkace": RELEASE},
    )


class SourceBuilderTests(unittest.TestCase):

    def test_builds_valid_source(self):
        source = make_source()

        self.assertEqual(source["name"], "IPA Update Source")
        self.assertEqual(len(source["apps"]), 1)

        app = source["apps"][0]

        self.assertEqual(app["version"], "1.1.9")
        self.assertEqual(
            app["bundleIdentifier"],
            "com.google.ios.youtube",
        )

    def test_generated_source_passes_validation(self):
        validate_source(make_source())

    def test_generates_versions_array(self):
        source = make_source()
        versions = source["apps"][0]["versions"]

        self.assertEqual(len(versions), 1)
        self.assertEqual(versions[0]["version"], "1.1.9")
        self.assertEqual(
            versions[0]["date"],
            RELEASE["versionDate"],
        )
        self.assertEqual(
            versions[0]["downloadURL"],
            RELEASE["downloadURL"],
        )

    def test_flat_fields_match_latest_version(self):
        app = make_source()["apps"][0]
        latest = app["versions"][0]

        self.assertEqual(app["version"], latest["version"])
        self.assertEqual(app["versionDate"], latest["date"])
        self.assertEqual(
            app["versionDescription"],
            latest["localizedDescription"],
        )
        self.assertEqual(app["downloadURL"], latest["downloadURL"])
        self.assertEqual(app["size"], latest["size"])

    def test_skips_disabled_apps(self):
        registry = copy.deepcopy(REGISTRY)
        registry["apps"][0]["enabled"] = False

        with self.assertRaises(SourceGenerationError):
            build_source(registry, {})

    def test_rejects_missing_release_result(self):
        with self.assertRaises(SourceGenerationError):
            build_source(REGISTRY, {})

    def test_rejects_duplicate_bundle_identifiers(self):
        source = make_source()
        source["apps"].append(copy.deepcopy(source["apps"][0]))

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_invalid_download_url(self):
        source = make_source()
        source["apps"][0]["downloadURL"] = (
            "http://example.com/app.ipa"
        )

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_invalid_size(self):
        source = make_source()
        source["apps"][0]["size"] = -1

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_missing_version(self):
        source = make_source()
        del source["apps"][0]["version"]

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_empty_versions_array(self):
        source = make_source()
        source["apps"][0]["versions"] = []

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_invalid_version_download_url(self):
        source = make_source()
        source["apps"][0]["versions"][0]["downloadURL"] = (
            "http://example.com/app.ipa"
        )

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_mismatched_latest_version(self):
        source = make_source()
        source["apps"][0]["versions"][0]["version"] = "1.2.0"

        with self.assertRaises(SourceValidationError):
            validate_source(source)

    def test_rejects_duplicate_versions(self):
        source = make_source()
        source["apps"][0]["versions"].append(
            copy.deepcopy(source["apps"][0]["versions"][0])
        )

        with self.assertRaises(SourceValidationError):
            validate_source(source)


if __name__ == "__main__":
    unittest.main()
