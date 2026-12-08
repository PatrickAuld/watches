import importlib.util
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

module_spec = importlib.util.spec_from_file_location(
    "publish_play", Path(__file__).with_name("publish_play.py")
)
publish_play = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(publish_play)
release_body = publish_play.release_body


class ReleaseBodyTests(unittest.TestCase):
    def test_full_production_rollout_is_completed(self):
        release = release_body("production", 321, "1.2.3", "Release 1.2.3", 100)["releases"][0]
        self.assertEqual(release["status"], "completed")
        self.assertNotIn("userFraction", release)

    def test_staged_production_rollout_sets_fraction(self):
        release = release_body("production", 321, "1.2.3", "Release 1.2.3", 25)["releases"][0]
        self.assertEqual(release["status"], "inProgress")
        self.assertEqual(release["userFraction"], 0.25)

    def test_testing_tracks_are_completed(self):
        release = release_body("alpha", 321, "1.2.3", "Release 1.2.3", 100)["releases"][0]
        self.assertEqual(release["status"], "completed")
        self.assertNotIn("userFraction", release)

    def test_partial_nonproduction_rollout_is_rejected(self):
        with self.assertRaises(ValueError):
            release_body("internal", 321, "1.2.3", "Release 1.2.3", 25)


class PairedPublishTests(unittest.TestCase):
    def publish(self, fail_watch=False):
        calls = []
        def request(method, url, token, body=None, content_type=None):
            calls.append((method, url, body))
            if method == "GET" and url.endswith("/tracks"):
                return {"tracks": [{"track": "internal"}, {"track": "wear:qa"}]}
            if url.endswith("/edits"):
                return {"id": "paired"}
            if url.endswith("uploadType=media"):
                if fail_watch and body == b"watch":
                    raise RuntimeError("watch upload rejected")
                return {"versionCode": 10 if body == b"phone" else 11}
            return {}
        with tempfile.TemporaryDirectory() as tmp:
            phone, watch = (Path(tmp) / name for name in ("phone.aab", "watch.aab"))
            phone.write_bytes(b"phone")
            watch.write_bytes(b"watch")
            args = SimpleNamespace(bundle=phone, wear_bundle=watch, package_name="example.app",
                                   track="internal", version_name="1", release_notes="paired", rollout_percent=100)
            with patch.dict("os.environ", PLAY_ACCESS_TOKEN="test"), patch.object(publish_play, "api_request", request):
                if fail_watch:
                    with self.assertRaisesRegex(RuntimeError, "watch upload rejected"):
                        publish_play.publish(args)
                else:
                    publish_play.publish(args)
        return calls

    def test_commits_both_form_factor_tracks_together(self):
        calls = self.publish()
        tracks = [(url.split("/")[-1], body["releases"][0]["versionCodes"])
                  for method, url, body in calls if method == "PUT"]
        self.assertEqual(tracks, [("internal", ["10"]), ("wear%3Aqa", ["11"])])
        self.assertTrue(calls[-1][1].endswith(":commit"))

    def test_watch_upload_failure_discards_phone_update(self):
        calls = self.publish(fail_watch=True)
        self.assertEqual(calls[-1][0], "DELETE")
        self.assertFalse(any(url.endswith(":commit") for _, url, _ in calls))


if __name__ == "__main__":
    unittest.main()
