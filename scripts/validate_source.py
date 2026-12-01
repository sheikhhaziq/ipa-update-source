
"""Validate generated AltSource documents."""

import re
from typing import Any
from urllib.parse import urlparse


class SourceValidationError(Exception):
    """Raised when a generated source is invalid."""


BUNDLE_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)


def _validate_https_url(
    url: Any,
    field_name: str,
) -> None:
    """Validate an HTTPS URL."""

    if not isinstance(url, str):
        raise SourceValidationError(
            f"{field_name} must be a string"
        )

    parsed_url = urlparse(url)

    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise SourceValidationError(
            f"{field_name} must be a valid HTTPS URL"
        )


def _validate_release(
    release: Any,
    prefix: str,
) -> None:
    """Validate one AltSource version entry."""

    if not isinstance(release, dict):
        raise SourceValidationError(
            f"{prefix} must be an object"
        )

    required_fields = (
        "version",
        "date",
        "downloadURL",
        "size",
    )

    for field in required_fields:
        if field not in release:
            raise SourceValidationError(
                f"{prefix} is missing {field}"
            )

    for field in ("version", "date"):
        value = release[field]

        if not isinstance(value, str) or not value.strip():
            raise SourceValidationError(
                f"{prefix}.{field} must be a non-empty string"
            )

    description = release.get("localizedDescription")

    if description is not None and not isinstance(description, str):
        raise SourceValidationError(
            f"{prefix}.localizedDescription must be a string"
        )

    _validate_https_url(
        release["downloadURL"],
        f"{prefix}.downloadURL",
    )

    size = release["size"]

    if (
        not isinstance(size, int)
        or isinstance(size, bool)
        or size <= 0
    ):
        raise SourceValidationError(
            f"{prefix}.size must be a positive integer"
        )


def validate_source(source: dict[str, Any]) -> None:
    """Validate the generated source structure and required fields."""

    if not isinstance(source, dict):
        raise SourceValidationError(
            "Source must be an object"
        )

    source_required_fields = (
        "name",
        "identifier",
        "apps",
    )

    for field in source_required_fields:
        if field not in source:
            raise SourceValidationError(
                f"Source is missing required field: {field}"
            )

    for field in ("name", "identifier"):
        if (
            not isinstance(source[field], str)
            or not source[field].strip()
        ):
            raise SourceValidationError(
                f"Source {field} must be a non-empty string"
            )

    apps = source["apps"]

    if not isinstance(apps, list) or not apps:
        raise SourceValidationError(
            "Source must contain at least one app"
        )

    seen_bundle_ids = set()

    app_required_fields = (
        "name",
        "bundleIdentifier",
        "developerName",
        "version",
        "versionDate",
        "versionDescription",
        "downloadURL",
        "size",
        "versions",
    )

    for index, app in enumerate(apps):
        prefix = f"apps[{index}]"

        if not isinstance(app, dict):
            raise SourceValidationError(
                f"{prefix} must be an object"
            )

        for field in app_required_fields:
            if field not in app:
                raise SourceValidationError(
                    f"{prefix} is missing {field}"
                )

        # Validate app metadata.
        for field in (
            "name",
            "bundleIdentifier",
            "developerName",
            "version",
            "versionDate",
        ):
            value = app[field]

            if not isinstance(value, str) or not value.strip():
                raise SourceValidationError(
                    f"{prefix}.{field} must be a non-empty string"
                )

        bundle_id = app["bundleIdentifier"]

        if not BUNDLE_ID_PATTERN.fullmatch(bundle_id):
            raise SourceValidationError(
                f"{prefix} has an invalid bundle identifier"
            )

        if bundle_id in seen_bundle_ids:
            raise SourceValidationError(
                f"Duplicate bundle identifier: {bundle_id}"
            )

        seen_bundle_ids.add(bundle_id)

        if not isinstance(app["versionDescription"], str):
            raise SourceValidationError(
                f"{prefix}.versionDescription must be a string"
            )

        # Validate the flat latest-release fields.
        _validate_https_url(
            app["downloadURL"],
            f"{prefix}.downloadURL",
        )

        if (
            not isinstance(app["size"], int)
            or isinstance(app["size"], bool)
            or app["size"] <= 0
        ):
            raise SourceValidationError(
                f"{prefix}.size must be a positive integer"
            )

        # Validate the versions array.
        versions = app["versions"]

        if not isinstance(versions, list) or not versions:
            raise SourceValidationError(
                f"{prefix}.versions must be a non-empty list"
            )

        seen_versions = set()

        for version_index, version in enumerate(versions):
            version_prefix = (
                f"{prefix}.versions[{version_index}]"
            )

            _validate_release(version, version_prefix)

            version_number = version["version"]

            if version_number in seen_versions:
                raise SourceValidationError(
                    f"{version_prefix} has a duplicate version"
                )

            seen_versions.add(version_number)

        # The first version is the latest and must match
        # the flat latest-release fields.
        latest = versions[0]

        if latest["version"] != app["version"]:
            raise SourceValidationError(
                f"{prefix} latest version does not match versions[0]"
            )

        if latest["date"] != app["versionDate"]:
            raise SourceValidationError(
                f"{prefix} latest date does not match versions[0]"
            )

        if latest["downloadURL"] != app["downloadURL"]:
            raise SourceValidationError(
                f"{prefix} latest download URL does not match versions[0]"
            )

        if latest["size"] != app["size"]:
            raise SourceValidationError(
                f"{prefix} latest size does not match versions[0]"
            )

        if (
            latest.get("localizedDescription", "")
            != app["versionDescription"]
        ):
            raise SourceValidationError(
                f"{prefix} latest description does not match versions[0]"
            )

    if "news" in source and not isinstance(source["news"], list):
        raise SourceValidationError(
            "Source news must be a list"
        )
