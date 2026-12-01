
"""Tests for application registry validation."""

import copy
import json
import unittest
from pathlib import Path

from scripts.registry_validator import (
    RegistryValidationError,
    validate_registry,
)


VALID_REGISTRY = {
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
            "repository": "itzzace/ytkace",
            "enabled": True,
            "developer_name": "itzzace",
            "subtitle": "YTKACE for iOS",
            "localized_description": "YTKACE iOS app.",
            "expected_bundle_identifier": "com.google.ios.youtube",
            "asset_selection": {
                "include": "YTKACE_*_YouTube_*.ipa",
                "exclude": ["*iOS16*"],
            },
        }
    ],
}


class RegistryValidatorTests(unittest.TestCase):

    def test_valid_registry(self):
        validate_registry(VALID_REGISTRY)

    def test_actual_registry_file(self):
        path = Path("config/apps.json")

        with path.open(encoding="utf-8") as file:
            registry = json.load(file)

        validate_registry(registry)

    def test_rejects_unsupported_schema_version(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["schema_version"] = 2

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_empty_apps(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"] = []

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_missing_source(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        del registry["source"]

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_missing_source_metadata(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        del registry["source"]["identifier"]

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_invalid_source_website(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["source"]["website"] = "http://example.com"

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_duplicate_ids(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"].append(
            copy.deepcopy(registry["apps"][0])
        )

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_invalid_app_id(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["id"] = "YTKACE"

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_invalid_repository(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["repository"] = "invalid-repository"

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_non_boolean_enabled(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["enabled"] = "true"

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_missing_asset_pattern(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["asset_selection"]["include"] = ""

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_invalid_exclude_patterns(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["asset_selection"]["exclude"] = [
            "",
            123,
        ]

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_non_object_registry(self):
        with self.assertRaises(RegistryValidationError):
            validate_registry([])

    def test_rejects_missing_app_metadata(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        del registry["apps"][0]["developer_name"]

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)

    def test_rejects_empty_app_metadata(self):
        registry = copy.deepcopy(VALID_REGISTRY)
        registry["apps"][0]["subtitle"] = ""

        with self.assertRaises(RegistryValidationError):
            validate_registry(registry)


if __name__ == "__main__":
    unittest.main()
