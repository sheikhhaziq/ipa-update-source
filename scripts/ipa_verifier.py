
"""Download and verify IPA metadata before source generation."""

import hashlib
import plistlib
import re
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any


TIMEOUT = 60
CHUNK_SIZE = 1024 * 1024
SHA256_PATTERN = re.compile(
    r"^sha256:[0-9a-f]{64}$",
    re.IGNORECASE,
)


class IPAVerificationError(Exception):
    """Raised when an IPA cannot be verified."""


def _download_ipa(
    download_url: str,
    destination: Path,
    expected_size: int,
    expected_digest: str | None = None,
) -> None:
    """Download an IPA and verify its size and optional SHA-256 digest."""

    if (
        not isinstance(download_url, str)
        or not download_url.startswith("https://")
    ):
        raise IPAVerificationError(
            "IPA download URL must use HTTPS"
        )

    if (
        expected_digest is not None
        and (
            not isinstance(expected_digest, str)
            or not SHA256_PATTERN.fullmatch(expected_digest)
        )
    ):
        raise IPAVerificationError(
            "IPA asset has an unsupported or invalid SHA-256 digest"
        )

    request = urllib.request.Request(
        download_url,
        headers={
            "User-Agent": "ipa-update-source",
            "Accept": "application/octet-stream",
        },
    )

    downloaded_size = 0
    sha256 = hashlib.sha256()

    try:
        with urllib.request.urlopen(
            request,
            timeout=TIMEOUT,
        ) as response:
            with destination.open("wb") as file:
                while True:
                    chunk = response.read(CHUNK_SIZE)

                    if not chunk:
                        break

                    file.write(chunk)
                    sha256.update(chunk)
                    downloaded_size += len(chunk)

    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        OSError,
        TimeoutError,
    ) as error:
        raise IPAVerificationError(
            f"Could not download IPA: {error}"
        ) from error

    if downloaded_size != expected_size:
        raise IPAVerificationError(
            "Downloaded IPA size does not match GitHub asset size "
            f"(expected {expected_size}, got {downloaded_size})"
        )

    if expected_digest is not None:
        actual_digest = f"sha256:{sha256.hexdigest()}"

        if actual_digest.lower() != expected_digest.lower():
            raise IPAVerificationError(
                "Downloaded IPA SHA-256 digest does not match "
                f"GitHub asset digest (expected {expected_digest}, "
                f"got {actual_digest})"
            )


def _read_main_app_info(ipa_path: Path) -> dict[str, Any]:
    """Read the main app's Info.plist from an IPA archive."""

    try:
        with zipfile.ZipFile(ipa_path) as archive:
            info_paths = [
                name
                for name in archive.namelist()
                if (
                    name.startswith("Payload/")
                    and name.count("/") == 2
                    and name.endswith(".app/Info.plist")
                )
            ]

            if len(info_paths) != 1:
                raise IPAVerificationError(
                    "Expected exactly one main app Info.plist, "
                    f"found {len(info_paths)}"
                )

            info_data = archive.read(info_paths[0])
            info = plistlib.loads(info_data)

    except (
        zipfile.BadZipFile,
        KeyError,
        plistlib.InvalidFileException,
        ValueError,
        OSError,
    ) as error:
        raise IPAVerificationError(
            f"Could not inspect IPA archive: {error}"
        ) from error

    if not isinstance(info, dict):
        raise IPAVerificationError(
            "IPA Info.plist is not a dictionary"
        )

    return info


def verify_ipa(
    release_result: dict[str, Any],
    app_config: dict[str, Any],
) -> dict[str, str]:
    """Download an IPA and verify its configured metadata."""

    expected_bundle_id = app_config.get(
        "expected_bundle_identifier"
    )
    expected_minimum_ios = app_config.get(
        "expected_minimum_ios_version"
    )

    if (
        not isinstance(expected_bundle_id, str)
        or not expected_bundle_id
    ):
        raise IPAVerificationError(
            "Missing expected_bundle_identifier in app configuration"
        )

    if (
        not isinstance(expected_minimum_ios, str)
        or not expected_minimum_ios
    ):
        raise IPAVerificationError(
            "Missing expected_minimum_ios_version in app configuration"
        )

    download_url = release_result.get("downloadURL")
    expected_size = release_result.get("size")
    expected_digest = release_result.get("digest")

    if (
        not isinstance(expected_size, int)
        or isinstance(expected_size, bool)
        or expected_size <= 0
    ):
        raise IPAVerificationError(
            "Release has an invalid IPA asset size"
        )

    with tempfile.TemporaryDirectory(
        prefix="ipa-verification-"
    ) as temporary_directory:
        ipa_path = Path(temporary_directory) / "app.ipa"

        # Preserve compatibility with existing three-argument mocks.
        # When a digest is available, it is always checked.
        if expected_digest is None:
            _download_ipa(
                download_url,
                ipa_path,
                expected_size,
            )
        else:
            _download_ipa(
                download_url,
                ipa_path,
                expected_size,
                expected_digest,
            )

        info = _read_main_app_info(ipa_path)

    bundle_id = info.get("CFBundleIdentifier")
    app_version = info.get("CFBundleShortVersionString")
    build_version = info.get("CFBundleVersion")
    minimum_ios = info.get("MinimumOSVersion")

    if bundle_id != expected_bundle_id:
        raise IPAVerificationError(
            "Bundle identifier mismatch: "
            f"expected {expected_bundle_id!r}, got {bundle_id!r}"
        )

    if not isinstance(app_version, str) or not app_version.strip():
        raise IPAVerificationError(
            "IPA is missing CFBundleShortVersionString"
        )

    if not isinstance(minimum_ios, str) or not minimum_ios.strip():
        raise IPAVerificationError(
            "IPA is missing MinimumOSVersion"
        )

    if minimum_ios != expected_minimum_ios:
        raise IPAVerificationError(
            "Minimum iOS version mismatch: "
            f"expected {expected_minimum_ios!r}, got {minimum_ios!r}"
        )

    expected_app_version = app_config.get("expected_app_version")

    if (
        expected_app_version is not None
        and app_version != expected_app_version
    ):
        raise IPAVerificationError(
            "App version mismatch: "
            f"expected {expected_app_version!r}, got {app_version!r}"
        )

    return {
        "bundle_identifier": bundle_id,
        "app_version": app_version,
        "build_version": (
            build_version if isinstance(build_version, str) else ""
        ),
        "minimum_ios_version": minimum_ios,
    }
