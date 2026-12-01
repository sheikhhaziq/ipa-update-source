
# Adding Apps to IPA Update Source

This guide explains how to add an iOS app to the IPA Update Source.

Every enabled app must pass IPA verification before it can be included in the generated AltStore source. Adding an entry to the registry does not bypass this requirement.

## 1. How the updater works

The updater runs through GitHub Actions:

1. Reads app configurations from `config/apps.json`.
2. Fetches the latest stable GitHub release for each enabled app.
3. Selects exactly one IPA matching the configured asset patterns.
4. Downloads the IPA if its verification cache cannot be reused.
5. Verifies its SHA-256 digest when GitHub provides one.
6. Inspects the IPA's `Info.plist`.
7. Checks its bundle identifier and minimum iOS version.
8. Generates and validates `repo.json`.
9. Commits updated source and verification cache files.

The workflow runs every six hours and can also be triggered manually.

The updater does not install apps automatically. Users refresh the source and initiate installation through their AltStore-compatible app.

## 2. Confirm the GitHub repository

Before adding an app, identify its official or trusted distribution repository.

Confirm:

- The repository belongs to the expected developer.
- Releases are publicly accessible.
- The repository publishes IPA assets through GitHub Releases.
- The latest stable release contains the intended IPA.
- The release and IPA are suitable for redistribution through this source.

Use the repository's `owner/repository` format.

Example:

`itzzace/ytkace`

The updater currently checks the latest stable release. It does not fall back to an older release if the latest release has no matching IPA.

## 3. Identify the correct IPA asset

Inspect the latest stable release and identify the exact IPA that should be distributed.

Check:

- Asset filename.
- Release tag and version.
- Whether multiple IPA variants are published.
- Whether variants target different iOS versions or devices.
- Whether the asset is actually an IPA and not a ZIP or another package.

Configure an include pattern that matches the intended asset.

For example:

```json
"asset_selection": {
  "include": "YTKACE_*_YouTube_*.ipa",
  "exclude": [
    "*iOS16*"
  ]
}
```

The selection rules must match exactly one asset.

**Important:** If zero or multiple assets match, source generation fails. Do not broaden the pattern simply to make the generator succeed. Identify the correct variant first.

## 4. Verify IPA metadata

Before enabling an app, obtain and inspect an actual IPA from its intended release.

Do not infer these values from the repository name, release tag, asset filename, or app listing.

### Bundle identifier

Inspect `CFBundleIdentifier` in the main app's `Info.plist`.

This becomes:

`expected_bundle_identifier`

### Minimum iOS version

Inspect `MinimumOSVersion` in the same `Info.plist`.

This becomes:

`expected_minimum_ios_version`

### App version

Inspect `CFBundleShortVersionString`.

This can optionally become:

`expected_app_version`

When configured, the updater rejects an IPA whose embedded app version does not match this value.

Remember that the GitHub release version and embedded app version can be different.

For example, YTKACE release `1.1.9` contains YouTube version `21.47.6`.

### Build version

The updater reads `CFBundleVersion` and records it in its verification cache. It is not currently a registry configuration field.

### Verification requirement

The actual IPA must pass the existing verification process before the app can enter `repo.json`.

The verifier checks:

- Downloaded file size against the GitHub asset size.
- SHA-256 digest against GitHub's digest when available.
- IPA archive integrity.
- Main app `Info.plist`.
- Expected bundle identifier.
- Expected minimum iOS version.
- Expected app version, if configured.

If verification fails, source generation stops and the existing catalogue is preserved.

## 5. Add the app to config/apps.json

Add a new object to the `apps` array.

Example template:

```json
{
  "id": "example-app",
  "name": "Example App",
  "repository": "owner/example-app",
  "enabled": true,
  "developer_name": "Example Developer",
  "subtitle": "Example App for iOS",
  "localized_description": "A short description of the app.",
  "expected_bundle_identifier": "com.example.app",
  "expected_minimum_ios_version": "17.0",
  "expected_app_version": "1.2.3",
  "asset_selection": {
    "include": "ExampleApp_*.ipa",
    "exclude": []
  }
}
```

Replace every example value with verified information.

### Field reference

| Field | Required | Description |
|---|---|---|
| `id` | Yes | Unique lowercase identifier; letters, numbers, underscores and hyphens |
| `name` | Yes | Display name |
| `repository` | Yes | GitHub `owner/repository` |
| `enabled` | Yes | Whether the app is included |
| `developer_name` | Yes | Developer name |
| `subtitle` | Yes | Short app subtitle |
| `localized_description` | Yes | App description |
| `expected_bundle_identifier` | Yes | Verified bundle identifier |
| `expected_minimum_ios_version` | Enabled apps | Verified `MinimumOSVersion` |
| `expected_app_version` | No | Optional exact embedded version requirement |
| `asset_selection.include` | Yes | Filename pattern for the intended IPA |
| `asset_selection.exclude` | No | Filename patterns to exclude |
| `icon_url` | No | HTTPS URL for an app icon |

### Registry rules

- App IDs must be unique.
- Enabled apps must have a non-empty minimum iOS version.
- Enabled apps must not share a bundle identifier.
- Repository names must use `owner/repository` format.
- Asset selection must identify exactly one IPA.
- Optional icon URLs must use HTTPS.
- Disabled apps may omit the expected minimum iOS version.
- Disabled apps do not participate in duplicate bundle identifier checks.

Do not add unverified metadata just to satisfy the schema.

## 6. Validate the configuration

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

Then generate the source:

```bash
python -m scripts.generate_source
```

The generator performs registry validation, release selection, IPA verification or an eligible cache reuse, source generation and source validation.

A successful run should report the selected asset and verified metadata.

Review the generated source:

```bash
python -m json.tool repo.json
```

Check the changes:

```bash
git diff --check
git status --short
git diff
```

Do not commit if any app has failed release selection or IPA verification.

## 7. Publish the app

Once local validation succeeds, commit the registry change and generated source.

Example:

```bash
git add config/apps.json repo.json
git commit -m "feat: add Example App to source"
git push origin main
```

GitHub Actions will run the same tests and generation process after the push only if the workflow is configured for that event; the current workflow uses a six-hour schedule and manual dispatch.

You can also trigger it manually from:

**GitHub → Actions → Update AltStore Source → Run workflow**

Check the workflow logs for successful release selection, IPA verification and source generation.

Refresh the source in your AltStore-compatible app to see the new entry.

## 8. Disable or remove an app

To temporarily stop publishing an app, set:

```json
"enabled": false
```

The app will be skipped during source generation.

To permanently remove it, delete its registry entry and commit the resulting source update.

Disabling an app is preferable when you may want to restore it later.

## 9. Verification cache

Verified metadata is stored in:

`.github/verified-assets.json`

The cache is reused only when the asset fingerprint and expected metadata match, including:

- Repository.
- GitHub asset ID.
- SHA-256 digest.
- Asset size.
- Download URL.
- Expected bundle identifier.
- Expected minimum iOS version.
- Expected app version.

If any of these change, the IPA must be downloaded and verified again.

If GitHub does not provide a valid SHA-256 digest, the asset is not eligible for cache reuse and must be downloaded and verified on subsequent runs.

Do not manually add verification records to this file. It is generated by the updater.

## 10. Security and maintenance rules

- Never bypass IPA verification.
- Never manually insert an app into `repo.json`.
- Never treat a filename or release description as proof of IPA metadata.
- Never publish an app whose repository or distribution rights are unclear.
- Do not use an older release as a fallback when the latest stable release is invalid.
- Preserve the last known-good source when generation fails.
- Keep registry changes, tests and generated source consistent.

The registry is the configuration interface. The updater and IPA verifier remain responsible for deciding whether an app is safe to publish.
