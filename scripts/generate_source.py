
"""Build and validate the LiveContainer source catalogue."""

import json
import os
from pathlib import Path
import tempfile

from scripts.github_client import get_latest_release
from scripts.ipa_verifier import verify_ipa
from scripts.registry_validator import validate_registry
from scripts.release_parser import select_release
from scripts.source_generator import build_source
from scripts.validate_source import validate_source
from scripts.verification_cache import (
    get_verified_metadata,
    load_cache,
    record_verified_metadata,
    write_cache_atomically,
)


ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "config" / "apps.json"
OUTPUT_PATH = ROOT / "repo.json"
VERIFICATION_CACHE_PATH = ROOT / ".github" / "verified-assets.json"


def load_registry() -> dict:
    with REGISTRY_PATH.open(encoding="utf-8") as file:
        registry = json.load(file)

    validate_registry(registry)
    return registry


def generate() -> tuple[dict, dict]:
    """Generate the source and updated verification cache."""

    registry = load_registry()
    cache = load_cache(VERIFICATION_CACHE_PATH)
    release_results = {}

    for app in registry["apps"]:
        if not app["enabled"]:
            continue

        app_id = app["id"]
        repository = app["repository"]

        print(f"Checking {app['name']} ({repository})...")

        release = get_latest_release(repository)
        result = select_release(release, app)

        print(f"  Selected {result['assetName']}")

        metadata = get_verified_metadata(
            cache,
            app,
            result,
        )

        if metadata is not None:
            print(
                "  Reusing verified IPA metadata "
                "(release asset unchanged)."
            )
        else:
            print("  Downloading IPA and verifying metadata...")

            metadata = verify_ipa(result, app)

            record_verified_metadata(
                cache,
                app,
                result,
                metadata,
            )

            print("  IPA verification completed.")

        print(
            "  Verified: "
            f"{metadata['bundle_identifier']} | "
            f"app version {metadata['app_version']} | "
            f"minimum iOS {metadata['minimum_ios_version']}"
        )

        release_results[app_id] = result

        print(f"  Release version: {result['version']}")

    source = build_source(registry, release_results)
    validate_source(source)

    return source, cache


def write_atomically(source: dict) -> None:
    """Write a validated source without risking the previous catalogue."""

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=OUTPUT_PATH.parent,
            prefix=".repo.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temporary_path = Path(file.name)

            json.dump(
                source,
                file,
                indent=2,
                ensure_ascii=False,
            )
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        temporary_path.replace(OUTPUT_PATH)

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> None:
    source, cache = generate()

    write_cache_atomically(
        VERIFICATION_CACHE_PATH,
        cache,
    )
    write_atomically(source)

    print()
    print(f"Source generated successfully: {OUTPUT_PATH}")
    print(f"Apps included: {len(source['apps'])}")


if __name__ == "__main__":
    main()
