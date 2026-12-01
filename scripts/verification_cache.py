
"""Persist verified IPA metadata for unchanged GitHub release assets."""

import json
import re
from pathlib import Path
from typing import Any


SHA256_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$", re.IGNORECASE)

CACHE_SCHEMA_VERSION = 1

METADATA_FIELDS = (
    "bundle_identifier",
    "app_version",
    "build_version",
    "minimum_ios_version",
)


def empty_cache() -> dict[str, Any]:
    """Return an empty verification cache."""

    return {
        "schema_version": CACHE_SCHEMA_VERSION,
        "assets": {},
    }


def load_cache(path: Path) -> dict[str, Any]:
    """Load the cache. Invalid or missing caches are treated as empty."""

    if not path.exists():
        return empty_cache()

    try:
        with path.open(encoding="utf-8") as file:
            cache = json.load(file)

        if (
            not isinstance(cache, dict)
            or cache.get("schema_version") != CACHE_SCHEMA_VERSION
            or not isinstance(cache.get("assets"), dict)
        ):
            return empty_cache()

        return cache

    except (OSError, json.JSONDecodeError):
        return empty_cache()


def _fingerprint(
    app_config: dict[str, Any],
    release_result: dict[str, Any],
) -> dict[str, Any] | None:
    """Build a fingerprint only when GitHub supplies a usable identity."""

    asset_id = release_result.get("asset_id")
    digest = release_result.get("digest")
    size = release_result.get("size")
    download_url = release_result.get("downloadURL")

    if (
        not isinstance(asset_id, int)
        or isinstance(asset_id, bool)
        or asset_id <= 0
        or not isinstance(digest, str)
        or not SHA256_PATTERN.fullmatch(digest)
        or not isinstance(size, int)
        or isinstance(size, bool)
        or size <= 0
        or not isinstance(download_url, str)
        or not download_url.startswith("https://")
    ):
        return None

    return {
        "repository": app_config["repository"],
        "asset_id": asset_id,
        "digest": digest.lower(),
        "size": size,
        "download_url": download_url,
        "expected_bundle_identifier": (
            app_config["expected_bundle_identifier"]
        ),
        "expected_minimum_ios_version": (
            app_config["expected_minimum_ios_version"]
        ),
        "expected_app_version": app_config.get("expected_app_version"),
    }


def get_verified_metadata(
    cache: dict[str, Any],
    app_config: dict[str, Any],
    release_result: dict[str, Any],
) -> dict[str, str] | None:
    """Return cached metadata only for an exact previously verified asset."""

    fingerprint = _fingerprint(app_config, release_result)

    if fingerprint is None:
        return None

    record = cache["assets"].get(app_config["id"])

    if not isinstance(record, dict):
        return None

    if record.get("fingerprint") != fingerprint:
        return None

    metadata = record.get("metadata")

    if not isinstance(metadata, dict):
        return None

    if any(
        not isinstance(metadata.get(field), str)
        for field in METADATA_FIELDS
    ):
        return None

    if (
        metadata["bundle_identifier"]
        != app_config["expected_bundle_identifier"]
        or metadata["minimum_ios_version"]
        != app_config["expected_minimum_ios_version"]
    ):
        return None

    expected_app_version = app_config.get("expected_app_version")

    if (
        expected_app_version is not None
        and metadata["app_version"] != expected_app_version
    ):
        return None

    return {
        field: metadata[field]
        for field in METADATA_FIELDS
    }


def record_verified_metadata(
    cache: dict[str, Any],
    app_config: dict[str, Any],
    release_result: dict[str, Any],
    metadata: dict[str, str],
) -> None:
    """Record verified metadata when the asset has a stable fingerprint."""

    fingerprint = _fingerprint(app_config, release_result)

    if fingerprint is None:
        return

    cache["assets"][app_config["id"]] = {
        "fingerprint": fingerprint,
        "metadata": {
            field: metadata[field]
            for field in METADATA_FIELDS
        },
    }


def write_cache_atomically(
    path: Path,
    cache: dict[str, Any],
) -> None:
    """Write the cache atomically."""

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")

    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(
                cache,
                file,
                indent=2,
                ensure_ascii=False,
            )
            file.write("\n")
            file.flush()

        temporary_path.replace(path)

    finally:
        if temporary_path.exists():
            temporary_path.unlink()
