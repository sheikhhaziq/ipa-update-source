
"""Select compatible IPA assets from a GitHub release."""

from fnmatch import fnmatch
from typing import Any


class ReleaseSelectionError(Exception):
    """Raised when a suitable IPA cannot be found."""


def select_release(
    release: dict[str, Any],
    app_config: dict[str, Any],
) -> dict[str, Any]:
    """Select the configured IPA from the latest release."""

    if release.get("draft") or release.get("prerelease"):
        raise ReleaseSelectionError(
            "Expected a published stable release"
        )

    selection = app_config["asset_selection"]
    include_pattern = selection["include"]
    exclude_patterns = selection.get("exclude", [])

    matching_assets = [
        asset
        for asset in release.get("assets", [])
        if fnmatch(asset["name"], include_pattern)
        and not any(
            fnmatch(asset["name"], pattern)
            for pattern in exclude_patterns
        )
    ]

    if len(matching_assets) != 1:
        raise ReleaseSelectionError(
            f"Expected exactly one matching IPA, "
            f"found {len(matching_assets)}"
        )

    asset = matching_assets[0]
    tag = release.get("tag_name", "")
    version = tag.removeprefix("v")

    if not version:
        raise ReleaseSelectionError(
            "Release has no valid version tag"
        )

    return {
        "version": version,
        "versionDate": release.get("published_at"),
        "versionDescription": release.get("body") or "",
        "downloadURL": asset["browser_download_url"],
        "size": asset["size"],
        "assetName": asset["name"],
        "asset_id": asset.get("id"),
        "digest": asset.get("digest"),
        "releaseURL": release["html_url"],
    }
