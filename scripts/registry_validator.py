
"""Validate the application registry configuration."""

import re
from typing import Any


class RegistryValidationError(Exception):
    """Raised when the application registry is invalid."""


APP_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
REPOSITORY_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"
)


def validate_registry(registry: dict[str, Any]) -> None:
    """Validate the complete application registry."""

    if not isinstance(registry, dict):
        raise RegistryValidationError(
            "Registry must be a JSON object"
        )

    if registry.get("schema_version") != 1:
        raise RegistryValidationError(
            "Unsupported registry schema_version"
        )

    source = registry.get("source")

    if not isinstance(source, dict):
        raise RegistryValidationError(
            "Registry must contain a source object"
        )

    source_required_fields = (
        "name",
        "identifier",
        "website",
        "subtitle",
        "description",
    )

    for field in source_required_fields:
        value = source.get(field)

        if not isinstance(value, str) or not value.strip():
            raise RegistryValidationError(
                f"source.{field} must be a non-empty string"
            )

    if not source["website"].startswith("https://"):
        raise RegistryValidationError(
            "source.website must use HTTPS"
        )

    apps = registry.get("apps")

    if not isinstance(apps, list) or not apps:
        raise RegistryValidationError(
            "Registry must contain a non-empty apps list"
        )

    seen_ids = set()
    seen_bundle_identifiers = set()

    for index, app in enumerate(apps):
        prefix = f"apps[{index}]"

        if not isinstance(app, dict):
            raise RegistryValidationError(
                f"{prefix} must be an object"
            )

        required_fields = (
            "id",
            "name",
            "repository",
            "enabled",
            "asset_selection",
            "developer_name",
            "subtitle",
            "localized_description",
            "expected_bundle_identifier",
        )

        for field in required_fields:
            if field not in app:
                raise RegistryValidationError(
                    f"{prefix} is missing required field: {field}"
                )

        app_id = app["id"]

        if (
            not isinstance(app_id, str)
            or not APP_ID_PATTERN.fullmatch(app_id)
        ):
            raise RegistryValidationError(
                f"{prefix}.id must contain lowercase letters, "
                "numbers, underscores or hyphens"
            )

        if app_id in seen_ids:
            raise RegistryValidationError(
                f"Duplicate app id: {app_id}"
            )

        seen_ids.add(app_id)

        for field in (
            "name",
            "developer_name",
            "subtitle",
            "localized_description",
            "expected_bundle_identifier",
        ):
            value = app.get(field)

            if not isinstance(value, str) or not value.strip():
                raise RegistryValidationError(
                    f"{prefix}.{field} must be a non-empty string"
                )

        if not isinstance(app["enabled"], bool):
            raise RegistryValidationError(
                f"{prefix}.enabled must be a boolean"
            )

        expected_minimum_ios = app.get(
            "expected_minimum_ios_version"
        )

        if app["enabled"] and (
            not isinstance(expected_minimum_ios, str)
            or not expected_minimum_ios.strip()
        ):
            raise RegistryValidationError(
                f"{prefix}.expected_minimum_ios_version "
                "is required for enabled apps and must be "
                "a non-empty string"
            )

        if expected_minimum_ios is not None and (
            not isinstance(expected_minimum_ios, str)
            or not expected_minimum_ios.strip()
        ):
            raise RegistryValidationError(
                f"{prefix}.expected_minimum_ios_version "
                "must be a non-empty string"
            )

        expected_app_version = app.get("expected_app_version")

        if expected_app_version is not None and (
            not isinstance(expected_app_version, str)
            or not expected_app_version.strip()
        ):
            raise RegistryValidationError(
                f"{prefix}.expected_app_version "
                "must be a non-empty string"
            )

        repository = app["repository"]

        if (
            not isinstance(repository, str)
            or not REPOSITORY_PATTERN.fullmatch(repository)
        ):
            raise RegistryValidationError(
                f"{prefix}.repository must use owner/repository format"
            )

        if app["enabled"]:
            bundle_identifier = app["expected_bundle_identifier"]

            if bundle_identifier in seen_bundle_identifiers:
                raise RegistryValidationError(
                    "Duplicate expected_bundle_identifier among "
                    f"enabled apps: {bundle_identifier}"
                )

            seen_bundle_identifiers.add(bundle_identifier)

        selection = app["asset_selection"]

        if not isinstance(selection, dict):
            raise RegistryValidationError(
                f"{prefix}.asset_selection must be an object"
            )

        include = selection.get("include")

        if not isinstance(include, str) or not include.strip():
            raise RegistryValidationError(
                f"{prefix}.asset_selection.include "
                "must be a non-empty string"
            )

        exclude = selection.get("exclude", [])

        if (
            not isinstance(exclude, list)
            or any(
                not isinstance(pattern, str) or not pattern.strip()
                for pattern in exclude
            )
        ):
            raise RegistryValidationError(
                f"{prefix}.asset_selection.exclude "
                "must be a list of non-empty strings"
            )

        icon_url = app.get("icon_url")

        if icon_url is not None and (
            not isinstance(icon_url, str)
            or not icon_url.startswith("https://")
        ):
            raise RegistryValidationError(
                f"{prefix}.icon_url must be an HTTPS URL"
            )
