
"""Generate a LiveContainer-compatible AltSource."""

from typing import Any


class SourceGenerationError(Exception):
    """Raised when source generation cannot be completed."""


def build_source(
    registry: dict[str, Any],
    release_results: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Build an AltSource document from registry and release data."""

    source_config = registry["source"]
    apps = []

    for app in registry["apps"]:
        if not app["enabled"]:
            continue

        app_id = app["id"]

        if app_id not in release_results:
            raise SourceGenerationError(
                f"Missing release result for {app_id}"
            )

        release = release_results[app_id]

        version_entry = {
            "version": release["version"],
            "date": release["versionDate"],
            "localizedDescription": release["versionDescription"],
            "downloadURL": release["downloadURL"],
            "size": release["size"],
        }

        generated_app = {
            "name": app["name"],
            "bundleIdentifier": app["expected_bundle_identifier"],
            "developerName": app["developer_name"],
            "subtitle": app["subtitle"],
            "localizedDescription": app["localized_description"],
            "version": release["version"],
            "versionDate": release["versionDate"],
            "versionDescription": release["versionDescription"],
            "downloadURL": release["downloadURL"],
            "size": release["size"],
            "versions": [version_entry],
        }

        if app.get("icon_url"):
            generated_app["iconURL"] = app["icon_url"]

        apps.append(generated_app)

    if not apps:
        raise SourceGenerationError(
            "Cannot generate a source without enabled apps"
        )

    return {
        "name": source_config["name"],
        "identifier": source_config["identifier"],
        "website": source_config["website"],
        "subtitle": source_config["subtitle"],
        "description": source_config["description"],
        "apps": apps,
        "news": [],
    }
