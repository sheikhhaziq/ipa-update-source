
import unittest

from scripts.release_parser import (
    ReleaseSelectionError,
    select_release,
)


APP_CONFIG = {
    "asset_selection": {
        "include": "YTKACE_*_YouTube_*.ipa",
        "exclude": ["*iOS16*"],
    },
}


def make_release(
    tag="v1.1.9",
    assets=None,
    prerelease=False,
    draft=False,
):
    return {
        "tag_name": tag,
        "draft": draft,
        "prerelease": prerelease,
        "published_at": "2026-11-22T23:14:00Z",
        "body": "Release notes",
        "html_url": (
            f"https://github.com/itzzace/ytkace/releases/tag/{tag}"
        ),
        "assets": assets or [],
    }


def make_asset(name):
    return {
        "name": name,
        "browser_download_url": f"https://example.com/{name}",
        "size": 1000000,
    }


class ReleaseParserTests(unittest.TestCase):

    def test_selects_ios17_ipa(self):
        release = make_release(
            assets=[
                make_asset(
                    "YTKACE_1.1.9_YouTube_21.47.6.ipa"
                ),
                make_asset(
                    "YTKACE_1.1.9_YouTube_iOS16_21.33.6.ipa"
                ),
            ]
        )

        result = select_release(release, APP_CONFIG)

        self.assertEqual(result["version"], "1.1.9")
        self.assertEqual(
            result["assetName"],
            "YTKACE_1.1.9_YouTube_21.47.6.ipa",
        )
        self.assertEqual(result["size"], 1000000)
        self.assertEqual(
            result["downloadURL"],
            "https://example.com/YTKACE_1.1.9_YouTube_21.47.6.ipa",
        )

    def test_rejects_prerelease(self):
        release = make_release(
            tag="v2.0.0-beta",
            assets=[
                make_asset(
                    "YTKACE_2.0.0-beta_YouTube_ipa.ipa"
                )
            ],
            prerelease=True,
        )

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_draft_release(self):
        release = make_release(
            assets=[
                make_asset(
                    "YTKACE_1.1.9_YouTube_21.47.6.ipa"
                )
            ],
            draft=True,
        )

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_release_without_matching_ipa(self):
        release = make_release(
            tag="v1.2.0",
            assets=[
                make_asset("YTKACE_1.2.0_YouTube.zip")
            ],
        )

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_multiple_matching_ipas(self):
        release = make_release(
            assets=[
                make_asset("YTKACE_a_YouTube_a.ipa"),
                make_asset("YTKACE_b_YouTube_b.ipa"),
            ]
        )

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_empty_assets(self):
        release = make_release()

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_missing_version_tag(self):
        release = make_release(
            tag="",
            assets=[
                make_asset("YTKACE_a_YouTube_a.ipa")
            ],
        )

        with self.assertRaises(ReleaseSelectionError):
            select_release(release, APP_CONFIG)

    def test_rejects_empty_release(self):
        with self.assertRaises(ReleaseSelectionError):
            select_release({}, APP_CONFIG)


if __name__ == "__main__":
    unittest.main()
