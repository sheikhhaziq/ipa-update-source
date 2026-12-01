
"""Minimal GitHub latest-release API client."""

import json
import urllib.error
import urllib.request


API_BASE = "https://api.github.com"
API_VERSION = "2022-11-28"
TIMEOUT = 30


class GitHubAPIError(Exception):
    """Raised when the GitHub API request fails."""


def get_latest_release(repository: str) -> dict:
    """Fetch the latest stable release."""

    if "/" not in repository:
        raise ValueError(
            f"Invalid repository format: {repository!r}"
        )

    url = f"{API_BASE}/repos/{repository}/releases/latest"

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "ipa-update-source",
        },
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=TIMEOUT,
        ) as response:
            data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        raise GitHubAPIError(
            f"GitHub API returned HTTP {error.code} "
            f"for {repository}"
        ) from error

    except urllib.error.URLError as error:
        raise GitHubAPIError(
            f"Could not reach GitHub: {error.reason}"
        ) from error

    except json.JSONDecodeError as error:
        raise GitHubAPIError(
            "GitHub returned invalid JSON"
        ) from error

    if not isinstance(data, dict):
        raise GitHubAPIError(
            "Unexpected GitHub release response"
        )

    return data
