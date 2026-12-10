"""Exercise the release planner against commit history and validate the catalog contract."""

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location("build_release", Path(__file__).with_name("build-release.py"))
BUILD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILD)


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.repo = Path(temp)
        self.enterContext(patch.object(BUILD, "ROOT", self.repo))
        self.git("init", "--quiet")
        self.git("config", "user.name", "Release Test")
        self.git("config", "user.email", "release-test@example.invalid")
        for slug, status in (("moons", "promoted"), ("sundial", "promoted"), ("sundial-ii", "draft")):
            self.write(f"faces/{slug}/face.yaml", f"id: {slug}\nname: {slug}\nstatus: {status}\n")
            self.write(f"faces/{slug}/watchface.xml", "<WatchFace />")
        self.base = self.commit("Published faces")

    def git(self, *args):
        return subprocess.check_output(("git", *args), cwd=self.repo, text=True).strip()

    def write(self, path, contents):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(contents)
        return file

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def plan(self, base):
        return BUILD.release_plan(BUILD.discover_faces(), base)

    def test_bootstrap_includes_all_promoted_faces(self):
        self.assertEqual(self.plan(None), ["moons", "sundial"])

    def test_only_apk_inputs_select_faces_across_multiple_commits(self):
        self.write("faces/moons/notes.md", "Design notes")
        self.write("apps/phone/build.gradle.kts", "Companion change")
        self.commit("Notes and companion")
        self.write("faces/sundial/assets/tick.png", "Changed asset")
        self.commit("Asset changed after publication")
        self.write("faces/sundial-ii/watchface.xml", "<WatchFace width='450' />")
        self.commit("Changed draft")
        self.assertEqual(self.plan(self.base), ["sundial"])

    def test_promotion_and_rename_are_discovered(self):
        self.write("faces/sundial-ii/face.yaml", "id: sundial-ii\nname: Sundial II\nstatus: promoted\n")
        (self.repo / "faces/moons").rename(self.repo / "faces/phases")
        self.write("faces/phases/face.yaml", "id: phases\nname: Phases\nstatus: promoted\n")
        self.commit("Promote and rename")
        self.assertEqual(self.plan(self.base), ["phases", "sundial-ii"])

    def test_shared_apk_changes_select_all_promoted_faces(self):
        self.write("watchface/build.gradle.kts", "Shared build change")
        self.commit("Changed shared build")
        self.assertEqual(self.plan(self.base), ["moons", "sundial"])

    def test_workflow_only_changes_leave_the_face_catalog_empty(self):
        self.write(".github/workflows/build-wear.yml", "Workflow change")
        self.commit("Changed workflow")
        self.assertEqual(self.plan(self.base), [])
        out = self.repo / "output"
        environment = {"WATCHES_KEYSTORE": "test-key", "GITHUB_RUN_NUMBER": "122", "GITHUB_SHA": self.base}
        with patch.dict("os.environ", environment), patch("sys.argv", ["build-release", "--output", str(out), "--faces"]):
            BUILD.main()
        self.assertEqual(json.loads((out / "catalog.json").read_text())["faces"], [])

    def test_selected_apk_and_catalog_keep_the_workflow_number(self):
        out = self.repo / "output"
        validator = self.write("validator.jar", "")
        environment = {"WATCHES_KEYSTORE": "test-key", "GITHUB_RUN_NUMBER": "128", "GITHUB_SHA": self.base}

        def run(command, *args):
            if command == BUILD.sys.executable:
                args[-1].write_bytes(b"test APK")
            return "Validation is successful\nGenerated token: test-token"

        arguments = ["build-release", "--validator", str(validator), "--output", str(out), "--faces", "sundial"]
        with patch.dict("os.environ", environment), patch("sys.argv", arguments), patch.object(BUILD, "run", side_effect=run) as calls:
            BUILD.main()
        self.assertEqual(calls.call_args_list[0].args, ("./gradlew", ":watchface:assembleDebug", "-PfaceSlug=sundial"))
        self.assertEqual(sorted(file.name for file in out.iterdir()), ["catalog.json", "sundial-128.apk"])
        face, = json.loads((out / "catalog.json").read_text())["faces"]
        self.assertEqual((face["slug"], face["versionCode"], face["versionName"]), ("sundial", 128, "0.1.128"))


if __name__ == "__main__":
    unittest.main()
