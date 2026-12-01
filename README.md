# IPA Update Source

A curated AltStore-compatible source for selected iOS apps distributed through GitHub Releases.

This project automatically checks configured GitHub repositories for new stable releases, verifies their IPA files, and updates the source catalogue. You can refresh the source in a compatible installer to discover newer versions.

## Source

**Source URL:**

`https://raw.githubusercontent.com/sheikhhaziq/ipa-update-source/main/repo.json`

Add this URL to a compatible AltStore source manager, such as LiveContainer.

## Features

- **Automated release checks** — checks configured repositories every six hours.
- **Manual updates** — trigger an update through GitHub Actions whenever needed.
- **Stable releases only** — ignores prereleases and draft releases.
- **IPA verification** — checks the actual app metadata inside each IPA before publishing it.
- **Integrity checks** — validates file size and SHA-256 digest when GitHub provides one.
- **Verification cache** — avoids downloading and verifying an unchanged IPA repeatedly.
- **Failure protection** — preserves the existing catalogue when an update fails.
- **Version history** — maintains version information in the generated source.

## How it works

```text
Configured app repositories
          |
          v
  Fetch latest stable release
          |
          v
   Find matching IPA asset
          |
          v
  Check verification cache
       /       \
    Valid     Not found
      |           |
      |      Download IPA
      |           |
      |      Verify integrity
      |           |
      |      Inspect Info.plist
       \         /
          |
          v
   Generate repo.json
          |
          v
   Commit updated files
          |
          v
  Refresh source in installer
```

The updater runs through GitHub Actions. It does not install applications automatically. You remain in control of when to install an available version.

## Adding an app

Apps are configured in `config/apps.json`.

Before adding an app, you must verify its IPA metadata and know its expected bundle identifier and minimum iOS version. The updater will reject an IPA that does not satisfy the configured requirements.

See **[ADDING_APPS.md](ADDING_APPS.md)** for the complete onboarding instructions.

## Running locally

### Requirements

- Python 3.12 or newer
- Git
- Internet access to GitHub

### Clone the repository

```bash
git clone https://github.com/sheikhhaziq/ipa-update-source.git
cd ipa-update-source
```

### Run tests

```bash
python -m unittest discover -s tests -v
```

### Generate the source

```bash
python -m scripts.generate_source
```

The generator validates the registry, checks the latest releases, verifies eligible IPA assets, and generates `repo.json`.

The verification cache is stored in:

```text
.github/verified-assets.json
```

## Automated updates

GitHub Actions runs the updater:

- Every six hours.
- Whenever manually triggered through the Actions tab.

The workflow runs the test suite before generating the source. If the generated files change, it commits and pushes the updates to `main`.

## Repository structure

```text
.
├── .github/
│   ├── workflows/
│   │   └── update-source.yml
│   └── verified-assets.json
├── config/
│   └── apps.json
├── scripts/
│   ├── github_client.py
│   ├── release_parser.py
│   ├── registry_validator.py
│   ├── source_generator.py
│   ├── validate_source.py
│   ├── ipa_verifier.py
│   ├── verification_cache.py
│   └── generate_source.py
├── tests/
├── ADDING_APPS.md
└── repo.json
```

## Important notes

- Only explicitly configured and enabled apps are included.
- Only the latest stable GitHub release is considered.
- An IPA must pass verification before it can enter the generated source.
- If the latest release has no matching IPA or verification fails, the existing catalogue is preserved.
- The updater does not fall back to older releases when the latest stable release is invalid.
- Installing or updating an app is always a user-initiated action in the compatible installer.

## License

See the repository's license information.