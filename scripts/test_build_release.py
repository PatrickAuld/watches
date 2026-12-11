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
        for slug in ("moons", "sundial"):
            self.write(f"faces/{slug}/face.yaml", f"id: {slug}\nname: {slug}\n")
            self.write(f"faces/{slug}/watchface.xml", "<WatchFace />")
        self.write("faces/sketch/face.yaml", "id: sketch\nname: Sketch\n")
        self.base = self.commit("Published faces")
        self.releases = []
        self.release_commits = {}
        self.record_release(120, self.base, "moons", "sundial")
        self.enterContext(patch.object(BUILD, "release_commit", side_effect=self.release_commits.__getitem__))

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

    def record_release(self, version, commit, *faces):
        tag = f"watches-build.{version}"
        self.releases.append({
            "tag": tag,
            "assets": ["catalog.json", "phone-debug.apk", "watch-debug.apk",
                       *(f"{slug}-{version}.apk" for slug in faces)],
        })
        self.release_commits[tag] = commit

    def plan(self):
        return BUILD.release_plan(BUILD.discover_faces(), self.releases)

    def test_bootstrap_includes_all_faces_with_xml(self):
        self.releases.clear()
        self.assertEqual(self.plan(), {"faces": ["moons", "sundial"], "companions": True})

    def test_only_apk_inputs_select_faces_across_multiple_commits(self):
        self.write("faces/moons/notes.md", "Design notes")
        self.write("apps/phone/build.gradle.kts", "Companion change")
        self.commit("Notes and companion")
        self.write("faces/sundial/assets/tick.png", "Changed asset")
        self.commit("Asset changed after publication")
        self.write("faces/sketch/notes.md", "Still sketching")
        self.commit("Face without XML")
        self.assertEqual(self.plan(), {"faces": ["sundial"], "companions": True})

    def test_new_xml_and_rename_are_discovered(self):
        self.write("faces/sketch/watchface.xml", "<WatchFace />")
        (self.repo / "faces/moons").rename(self.repo / "faces/phases")
        self.write("faces/phases/face.yaml", "id: phases\nname: Phases\n")
        self.commit("Add XML and rename")
        self.assertEqual(self.plan(), {"faces": ["phases", "sketch"], "companions": False})

    def test_shared_apk_changes_select_all_faces(self):
        self.write("watchface/build.gradle.kts", "Shared build change")
        self.commit("Changed shared build")
        self.assertEqual(self.plan(), {"faces": ["moons", "sundial"], "companions": False})

    def test_metadata_and_notes_changes_need_no_release(self):
        self.write("faces/moons/face.yaml", "id: moons\nname: Moons\ndescription: Renamed\n")
        self.write("faces/sundial/notes.md", "More design history")
        self.commit("Site-only face changes")
        self.assertEqual(self.plan(), {"faces": [], "companions": False})

    def test_workflow_only_changes_need_no_release(self):
        self.write(".github/workflows/build-wear.yml", "Workflow change")
        self.commit("Changed workflow")
        self.assertEqual(self.plan(), {"faces": [], "companions": False})

    def test_companion_only_release_does_not_advance_face_baselines(self):
        self.write("apps/phone/build.gradle.kts", "Companion change")
        self.write("faces/moons/watchface.xml", "<WatchFace width='450' />")
        self.record_release(121, self.commit("Published companions only"))
        self.assertEqual(self.plan(), {"faces": ["moons"], "companions": False})

        self.record_release(122, self.git("rev-parse", "HEAD"), "moons")
        self.assertEqual(self.plan(), {"faces": [], "companions": False})

    def test_revert_to_last_shipped_face_needs_no_release(self):
        self.write("faces/moons/watchface.xml", "<WatchFace width='450' />")
        self.write("faces/sundial/watchface.xml", "<WatchFace height='450' />")
        self.record_release(121, self.commit("Published sundial only"), "sundial")
        self.write("faces/moons/watchface.xml", "<WatchFace />")
        self.commit("Revert unpublished moons change")
        self.assertEqual(self.plan(), {"faces": [], "companions": False})

    def test_face_missing_from_release_history_gets_first_release(self):
        self.releases.clear()
        self.record_release(121, self.base, "sundial")
        self.assertEqual(self.plan(), {"faces": ["moons"], "companions": False})

    def test_companion_changes_leave_the_face_catalog_empty(self):
        self.write("apps/phone/build.gradle.kts", "Companion change")
        commit = self.commit("Changed companions")
        self.assertEqual(self.plan(), {"faces": [], "companions": True})
        out = self.repo / "output"
        environment = {"WATCHES_KEYSTORE": "test-key", "GITHUB_RUN_NUMBER": "122", "GITHUB_SHA": commit}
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
